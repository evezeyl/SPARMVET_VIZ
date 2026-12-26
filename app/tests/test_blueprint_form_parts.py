"""BLUEPRINT's parts of a form (BLUEPRINT.md section 2.2): every key of a field, the source of a table, what an added line means, a join's columns and display
names, the mapping, the layers and the Gallery axes of a plot, and the sections a recipe does not have yet.

Each test reads the recipe back after the change. MUTATIONS each must fail: a Save writes a box that was not touched; a part is written as several changes (one
undo does not take all of it back); a section that is absent is not made; an emptied yes/no is written as false.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_form_parts.py -q

# @deps
# consumes: app/blueprint/form_model.py, app/blueprint/screen_model.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
from __future__ import annotations

import pytest

from app.blueprint.form_model import BadValue, element_value
from app.blueprint.form_text import as_browser, element_control
from app.blueprint.screen_model import Done, Refused, ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem
from blueprint_arch.draft_session import DraftStore

from app.tests.blueprint_recipe_fixture import CLEAN, write_source


@pytest.fixture
def model(tmp_path):
    store = DraftStore(tmp_path / "bp")
    session = store.import_recipe(write_source(tmp_path / "src", CLEAN), name="Demo", copy_outside=True).session
    return ScreenModel(session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))


def _sel(model, kind, ident=None):
    for node in model.tree():
        if node.kind == kind:
            sel = model.selection(node.key)
            if ident is None or sel.ident == ident:
                return sel
    raise AssertionError(f"no {kind} {ident}")


def _part(model, sel, ident, **more):
    return next(p for p in model.parts(sel, **more) if p.ident == ident)


def _got(part, **changed):
    """What a browser holds for every box of a part (untouched), with some boxes changed."""
    got = {row.name: as_browser(row.control) for row in part.rows if row.control is not None}
    return got | changed


def _text(model):
    return model.files()[0][1]


def _the_plot(model):
    return _sel(model, "plot")


def _walk(raw, path):
    for key in path:
        raw = raw[key]
    return raw


# -- fields of a table ---------------------------------------------------------------------------------------------------------------------------------------
def test_a_field_takes_every_key_as_one_change_and_an_untouched_box_writes_nothing(model):
    sel = _sel(model, "fields", "T")
    name = model.fields_of(sel)[1]["name"]
    part = model.field_part(sel, name)
    keys = {row.path[-1] for row in part.rows}
    assert {"type", "ui_label", "original_name", "null_values", "strip", "is_entity_id"} <= keys
    assert "categories" not in keys and "time_zone" not in keys, "a key of another type is not offered"
    before = _text(model)
    assert model.save_part(part, _got(part)) == Done("Nothing changed.") and _text(model) == before

    result = model.save_part(part, _got(part, **{"field.ui_label": "Group", "field.null_values": "NA, -", "field.strip": "true"}))
    assert isinstance(result, Done)
    held = _walk(model.raw(), sel.path + ("input_fields", name))
    assert held["ui_label"] == "Group" and held["null_values"] == ["NA", "-"] and held["strip"] is True
    model.undo()
    assert _text(model) == before, "one Save is one change"


def test_a_value_the_box_shows_in_another_form_is_left_as_written(model):
    """A number written where text is expected shows as text in its box; a Save that does not touch the box must not turn it into text."""
    sel = _sel(model, "fields", "T")
    name = model.fields_of(sel)[1]["name"]
    model.write_values([(sel.path + ("input_fields", name, "ui_label"), 2024)], "Add")
    before = _text(model)
    part = model.field_part(sel, name)
    assert model.save_part(part, _got(part)) == Done("Nothing changed.") and _text(model) == before


def test_an_emptied_yes_no_is_taken_away_not_written_as_false(model):
    sel = _sel(model, "fields", "T")
    name = model.fields_of(sel)[1]["name"]
    part = model.field_part(sel, name)
    model.save_part(part, _got(part, **{"field.strip": "true"}))
    part = model.field_part(sel, name)
    model.save_part(part, _got(part, **{"field.strip": ""}))
    assert "strip" not in _walk(model.raw(), sel.path + ("input_fields", name))


def test_the_keys_of_a_type_appear_with_it_and_a_number_box_takes_a_number_only(model):
    sel = _sel(model, "fields", "T")
    name = model.fields_of(sel)[1]["name"]
    model.set_field_type(sel, name, "Decimal")
    part = model.field_part(sel, name)
    assert {"precision", "scale"} <= {row.path[-1] for row in part.rows}
    before = _text(model)
    assert isinstance(model.save_part(part, _got(part, **{"field.precision": "many"})), Refused) and _text(model) == before
    model.save_part(part, _got(part, **{"field.precision": "10"}))
    assert _walk(model.raw(), sel.path + ("input_fields", name))["precision"] == 10


def test_add_a_field(model):
    sel = _sel(model, "fields", "T")
    before = _text(model)
    for name, type_name in (("", "String"), ("extra", ""), (model.fields_of(sel)[0]["name"], "String")):
        assert isinstance(model.add_field(sel, name, type_name), Refused)
    assert _text(model) == before
    assert isinstance(model.add_field(sel, "extra", "Int64"), Done)
    assert _walk(model.raw(), sel.path + ("input_fields",))["extra"] == {"type": "Int64"}
    assert model.field_part(sel, "no_such") is None


# -- the table: source, completion, engine -----------------------------------------------------------------------------------------------------------------------
def test_the_completion_block_and_the_engine_of_a_table_are_made_when_absent(model):
    sel = _sel(model, "table", "T")
    assert "data_engine" not in _walk(model.raw(), sel.path + ("tier1",))
    part = _part(model, sel, "completion")
    before = _text(model)
    model.save_part(part, _got(part, **{"completion.marker": "T_added", "completion.meaning": "No line in T."}))
    assert _walk(model.raw(), sel.path + ("completion",)) == {"marker": "T_added", "meaning": "No line in T."}
    model.undo()
    assert _text(model) == before
    engine = _part(model, sel, "engine")
    model.save_part(engine, _got(engine, **{"tier1.data_engine": "polars"}))
    assert _walk(model.raw(), sel.path + ("tier1",))["data_engine"] == "polars"
    source = _part(model, sel, "source")
    assert [row.path[-1] for row in source.rows] == ["type"]


def test_the_sections_info_entity_and_plot_defaults_are_made_by_the_first_value(model):
    for section, key, typed in (("entity", "noun", "sample"), ("plot_defaults", "random_state", "7")):
        assert section not in model.raw()
        sel = model.selection({"entity": "entity", "plot_defaults": "defaults"}[section])
        assert sel is not None, "offered although the recipe does not have it"
        part = model.keys_part(sel)
        assert isinstance(model.save_part(part, _got(part, **{key: typed})), Done)
        assert model.raw()[section] == {key: int(typed) if typed.isdigit() else typed}


@pytest.mark.parametrize("section, key, values", [
    ("entity", "noun", {"noun": "sample", "plural": "samples"}),
    ("plot_defaults", "random_state", {"random_state": "7"})])
def test_a_section_goes_with_its_last_key_in_the_same_change(model, section, key, values):
    sel = model.selection({"entity": "entity", "plot_defaults": "defaults"}[section])
    part = model.keys_part(sel)
    model.save_part(part, _got(part, **values))
    written = _text(model)
    part = model.keys_part(model.selection(sel.key))
    assert isinstance(model.save_part(part, _got(part, **{name: "" for name in values})), Done)
    assert section not in model.raw(), "no empty section stays behind"
    model.undo()
    assert _text(model) == written, "one Save is one change"


def test_one_key_left_keeps_its_section_and_info_stays_when_emptied(model):
    sel = model.selection("entity")
    part = model.keys_part(sel)
    model.save_part(part, _got(part, noun="sample", plural="samples"))
    part = model.keys_part(model.selection("entity"))
    model.save_part(part, _got(part, noun=""))
    assert model.raw()["entity"] == {"plural": "samples"}
    model.remove_key_at(("entity", "plural"), "Remove")
    assert "entity" not in model.raw()
    for key in list(model.raw()["info"]):
        model.remove_key_at(("info", key), "Remove")
    assert model.raw()["info"] == {}, "the recipe requires info"


def test_an_emptied_completion_goes_with_its_last_key(model):
    sel = _sel(model, "table", "T")
    assert "completion" in _walk(model.raw(), sel.path)
    part = _part(model, sel, "completion")
    model.save_part(part, _got(part, **{row.name: "" for row in part.rows}))
    assert "completion" not in _walk(model.raw(), sel.path)


def test_the_single_key_setter_takes_the_emptied_section_too(model):
    sel = model.selection("entity")
    part = model.keys_part(sel)
    assert isinstance(model.save_part(part, _got(part, noun="sample")), Done)
    assert isinstance(model.set_value(model.selection("entity"), "noun", "text", ""), Done)
    assert "entity" not in model.raw()


def test_the_two_keys_of_a_gallery_example_have_a_box_on_the_info_card(model):
    part = model.keys_part(model.selection("info"))
    rows = {row.name: row for row in part.rows}
    for name in ("submission_date", "source_url"):
        assert rows[name].control is not None and rows[name].help.startswith("Only for a Gallery example"), rows[name]
    assert not model.is_gallery_recipe(model.raw())                                  # an empty box writes nothing
    assert model.save_part(part, _got(part)) == Done("Nothing changed.")
    model.save_part(part, _got(part, submission_date="2026-12-26", source_url="https://example.org/m"))
    info = model.raw()["info"]
    assert info["submission_date"] == "2026-12-26" and info["source_url"] == "https://example.org/m"
    assert model.is_gallery_recipe(model.raw())


# -- a join ------------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_from_of_a_join_keeps_the_order_chosen_and_labels_are_added_and_removed(model):
    sel = _sel(model, "join")
    part = _part(model, sel, "from")
    held = list(part.rows[0].control.shown)
    before = _text(model)
    assert model.save_part(part, _got(part)) == Done("Nothing changed.") and _text(model) == before
    model.save_part(part, _got(part, **{"from": tuple(reversed(held))}))
    assert _walk(model.raw(), sel.path + ("from",)) == list(reversed(held))
    model.undo()

    labels = _part(model, sel, "labels")
    column = labels.add_choices["column"][0]
    assert isinstance(model.add_entry(sel, "labels", column, ""), Refused)
    assert isinstance(model.add_entry(sel, "labels", column, "Shown name"), Done)
    assert _walk(model.raw(), sel.path + ("labels",)) == {column: "Shown name"}
    assert isinstance(model.add_entry(sel, "labels", column, "Other"), Refused)
    row = _part(model, sel, "labels").rows[0]
    assert row.remove
    model.remove_key_at(row.path, "Remove")
    assert "labels" not in _walk(model.raw(), sel.path), "the emptied section goes with its last key"


def test_the_place_a_plot_reads_stays_among_its_single_keys_and_a_join_shows_it_once(model):
    assert "from" in {row.name for row in model.keys_part(_the_plot(model)).rows}
    assert "from" not in {row.name for row in model.keys_part(_sel(model, "join")).rows}


# -- a plot ------------------------------------------------------------------------------------------------------------------------------------------------------
def test_the_mapping_offers_the_columns_of_what_the_plot_draws_from(model):
    sel = _the_plot(model)
    part = _part(model, sel, "mapping")
    assert part.add == "mapping"
    assert "x" in part.add_choices["aesthetic"] or "x" in {row.label for row in part.rows}
    columns = set(part.add_choices["column"])
    source = _walk(model.raw(), sel.path + ("from",))
    assert columns == set(model.columns_of_place(model.raw(), source).names) and columns
    before = _text(model)
    assert model.save_part(part, _got(part)) == Done("Nothing changed.") and _text(model) == before
    aesthetic = "alpha"
    assert isinstance(model.add_entry(sel, "mapping", aesthetic, sorted(columns)[0]), Done)
    assert _walk(model.raw(), sel.path + ("mapping", aesthetic)) == sorted(columns)[0]
    row = next(r for r in _part(model, sel, "mapping").rows if r.label == aesthetic)
    model.remove_key_at(row.path, "Remove")
    assert aesthetic not in _walk(model.raw(), sel.path + ("mapping",))


def test_layers_are_added_ordered_given_arguments_and_removed(model):
    sel = _the_plot(model)
    start = [layer["name"] for layer in model.layers_of(sel)]
    assert isinstance(model.add_layer(sel, "no_such_component"), Refused)
    assert isinstance(model.add_layer(sel, "plotnine_geom_point"), Done)
    n = len(start)
    assert [layer["name"] for layer in model.layers_of(sel)] == start + ["plotnine_geom_point"]
    part = _part(model, sel, "layer", layer=n)
    assert {"arg.alpha", "arg.size"} <= {row.name for row in part.rows}
    before = _text(model)
    assert model.save_part(part, _got(part)) == Done("Nothing changed.") and _text(model) == before
    model.save_part(part, _got(part, **{"arg.alpha": "0.5", "arg.size": "3"}))
    assert model.layers_of(sel)[n]["params"] == {"alpha": 0.5, "size": 3}
    model.undo()
    assert _text(model) == before
    assert isinstance(model.move_layer(sel, n, n - 1), Done)
    assert model.layers_of(sel)[n - 1]["name"] == "plotnine_geom_point"
    assert isinstance(model.remove_layer(sel, n - 1), Done)
    assert [layer["name"] for layer in model.layers_of(sel)] == start
    assert isinstance(model.remove_layer(sel, 99), Refused)


@pytest.mark.parametrize("typed", ["abc", "'0.5'", "true"])
def test_an_argument_that_takes_a_number_says_when_it_holds_none(model, typed):
    sel = _the_plot(model)
    model.add_layer(sel, "plotnine_geom_point")
    n = len(model.layers_of(sel)) - 1
    part = _part(model, sel, "layer", layer=n)
    assert not any(row.problems for row in part.rows)
    assert isinstance(model.save_part(part, _got(part, **{"arg.alpha": typed})), Done)          # never blocked: it is written, and said
    said = next(row for row in _part(model, sel, "layer", layer=n).rows if row.name == "arg.alpha").problems
    assert any("not a number" in problem for problem in said), said
    part = _part(model, sel, "layer", layer=n)
    model.save_part(part, _got(part, **{"arg.alpha": "0.5"}))
    assert not next(row for row in _part(model, sel, "layer", layer=n).rows if row.name == "arg.alpha").problems


def test_the_gallery_axes_are_offered_for_a_gallery_recipe_only(model):
    sel = _the_plot(model)
    assert "taxonomy" not in {p.ident for p in model.parts(sel)}
    model.write_values([(("info", "submission_date"), "2026-12-26")], "Add")
    taxonomy = _part(model, sel, "taxonomy")
    assert [row.path[-1] for row in taxonomy.rows] == ["family", "pattern", "difficulty", "show", "sample_size"]
    model.save_part(taxonomy, _got(taxonomy, **{"axis.family": "Ranking"}))
    assert _walk(model.raw(), sel.path + ("taxonomy",)) == {"family": "Ranking"}


def test_a_value_of_each_kind():
    number = element_control("whole_number", None)
    assert element_value("whole_number", number, " 4 ") == 4
    with pytest.raises(BadValue):
        element_value("whole_number", number, "four")


# -- the texts beside a figure (D-1961, D-1963) --------------------------------------------------------------------------------------------------------------
def test_remarks_are_one_box_line_each_and_keep_their_commas(model):
    sel = _the_plot(model)
    remarks = ["Each dot is one isolate, coloured by country.", '<img src=x onerror=alert(1)> "quoted", [a](javascript:x)']
    controls = {f.key: (f, control) for f, control in model.element_controls(sel)}
    assert controls["figure_remarks"][0].kind == "line_list"
    assert controls["figure_caption"][0].kind == "long_text"
    for key, kind, value in model.changed_values(sel, {"figure_remarks": "\n".join(remarks) + "\n\n"}):
        model.set_value(sel, key, kind, value)
    assert _walk(model.raw(), sel.path + ("figure_remarks",)) == remarks

    box = {f.key: control for f, control in model.element_controls(_the_plot(model))}["figure_remarks"]
    assert box.shown == "\n".join(remarks)
    assert model.changed_values(_the_plot(model), {"figure_remarks": as_browser(box)}) == [], "an untouched box writes nothing"

    model.set_value(sel, "figure_remarks", "line_list", "")
    assert "figure_remarks" not in _walk(model.raw(), sel.path)


def test_a_remark_that_holds_a_line_break_is_not_edited_in_a_box():
    assert element_control("line_list", ["one\ntwo"]) is None
