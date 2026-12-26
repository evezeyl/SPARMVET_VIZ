"""BLUEPRINT forms never change a recipe on their own: Save of an untouched form writes nothing, and Save after one change changes that place only.

Over every form of every table, join, group, plot and step of every shipped recipe and Gallery example, through the calls the screen makes (`ScreenModel`), with the
value each box holds when the user does nothing (`form_text.as_browser`).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_form_round_trip.py -q

# @deps
# consumes: app/blueprint/form_text.py, app/blueprint/screen_model.py, app/tests/test_every_recipe_follows_the_spec.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
import datetime
import difflib
from pathlib import Path

import polars as pl
import pytest

from app.blueprint import screen_model
from app.blueprint.form_text import (EMPTY_TOKEN, NOT_A_COLUMN, NOT_IN_LIST, as_browser, element_control, format_list, format_text, param_control, parse_list,
                                     param_value, parse_text, untouched)
from app.blueprint.screen_model import Done, ScreenModel, Shared, coerce_param
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem
from app.tests.blueprint_recipe_fixture import CLEAN, write_source
from app.tests.test_every_recipe_follows_the_spec import GALLERY_RECIPES, RECIPE_FILES, rel
from blueprint_arch.draft_session import DraftStore, SessionRefused
from transformer.actions.base import AVAILABLE_WRANGLING_ACTIONS
from utils.errors import TransformationError
from utils.recipe_edit import same_recipe

ALL_RECIPES = RECIPE_FILES + GALLERY_RECIPES


def _open(tmp_path: Path, source: Path, **settings) -> ScreenModel:
    session = DraftStore(tmp_path / "bp").import_recipe(source, name="R", copy_outside=True).session
    return ScreenModel(session, BlueprintSettings(tmp_path / "bp", name_check=name_problem, **settings))


def _model(tmp_path: Path, source: Path) -> ScreenModel:
    try:
        model = _open(tmp_path, source)
    except SessionRefused as refusal:
        pytest.skip(f"BLUEPRINT refuses to import it: {refusal}")
    if model.raw() is None:
        pytest.skip("the recipe cannot be read, so it has no form")
    return model


def _selections(model: ScreenModel):
    for node in model.tree():
        sel = model.selection(node.key)
        if sel is not None:
            yield sel


def _bytes(model: ScreenModel) -> dict:
    folder = model.session.recipe_folder
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in folder.rglob("*.yaml")}


def _shown(controls) -> dict:
    return {key: as_browser(control) for key, control in controls}


def _element_boxes(model, sel):
    return [(f.key, control) for f, control in model.element_controls(sel) if control is not None]


def _steps(model):
    for sel in _selections(model):
        if sel.kind == "tier":
            for index, step in enumerate(model.steps(sel)):
                if isinstance(step, dict) and step.get("action") in (model.catalogs.get("actions") or {}):
                    yield sel, index, step


def test_there_are_recipes_and_forms_to_check(tmp_path):
    assert len(ALL_RECIPES) > 40
    model = _model(tmp_path, ALL_RECIPES[0])
    assert any(_element_boxes(model, s) for s in _selections(model)) and any(True for _ in _steps(model))


@pytest.mark.parametrize("source", ALL_RECIPES, ids=rel)
def test_save_of_every_untouched_form_writes_nothing(tmp_path, source):
    model = _model(tmp_path, source)
    before = _bytes(model)
    for sel in _selections(model):
        if sel.element is not None:
            assert model.changed_values(sel, _shown(_element_boxes(model, sel))) == [], sel.key
    for sel, index, step in _steps(model):
        action = step["action"]
        _, _, controls = model.step_controls(sel, action, index)
        made = model.step_from_form(sel, action, index, _shown(controls.items()))
        assert same_recipe(made, step), (sel.key, index, step, made)
        assert model.replace_step(sel, index, made).what == "Nothing changed."
    assert _bytes(model) == before and not model.can_undo()


@pytest.mark.parametrize("source", ALL_RECIPES, ids=rel)
def test_every_box_can_say_the_value_it_shows(tmp_path, source, monkeypatch):
    """Read every box as if the user had typed what it shows: the value must be the one the recipe holds, so no box shows less than it holds."""
    model = _model(tmp_path, source)
    monkeypatch.setattr(screen_model, "untouched", lambda control, got: False)
    for sel, index, step in _steps(model):
        action = step["action"]
        _, _, controls = model.step_controls(sel, action, index)
        made = model.step_from_form(sel, action, index, _shown(controls.items()))
        assert made == step, (sel.key, index, step, made)
    for sel in _selections(model):
        if sel.element is None:
            continue
        raw = model.raw()
        body = model._at(raw, sel.path) if sel.path else raw
        body = body if isinstance(body, dict) else {}       # `entity` and `plot_defaults` are offered when the recipe does not have them yet
        for key, kind, value in model.changed_values(sel, _shown(_element_boxes(model, sel))):
            if key not in body:
                assert value in ("", []), (sel.key, key, value)
            elif kind == "text_list":
                assert value == body[key], (sel.key, key)
            elif kind in ("text", "choice") and isinstance(body[key], str):
                assert value == body[key].replace("\n", "") or value == body[key], (sel.key, key)


def _lines_changed(before: dict, after: dict) -> list:
    changed = []
    for name in before:
        if before[name] != after[name]:
            diff = difflib.ndiff(before[name].decode().splitlines(), after[name].decode().splitlines())
            changed.append((name, [line for line in diff if line[:2] in ("- ", "+ ")]))
    return changed


@pytest.mark.parametrize("source", ALL_RECIPES, ids=rel)
def test_save_after_one_change_changes_only_that_place(tmp_path, source):
    """One changed box per form (the first text one, the first list one) and one changed step comment per tier: one edit, one file, the lines of that key only."""
    model = _model(tmp_path, source)
    for sel in _selections(model):
        if sel.element is None:
            continue
        boxes = _element_boxes(model, sel)
        picked = {}
        for key, control in boxes:
            if control.read in ("text", "list") and control.shown:
                picked.setdefault(control.read, key)
        for read, key in picked.items():
            got = _shown(boxes)
            got[key] += ", zz" if read == "list" else " zz"
            changed = model.changed_values(sel, got)
            assert [c[0] for c in changed] == [key], (sel.key, key, changed)
            if key == "id":
                continue
            before = _bytes(model)
            result = model.set_value(sel, *changed[0], change_shared=True)
            assert isinstance(result, Done), (sel.key, key, result)
            lines = _lines_changed(before, _bytes(model))
            assert len(lines) == 1 and any("zz" in line for line in lines[0][1]), (sel.key, key, lines)
            model.undo()
            assert _bytes(model) == before
    done = set()
    for sel, index, step in _steps(model):
        if sel.key in done or "comment" in step:
            continue
        done.add(sel.key)
        _, _, controls = model.step_controls(sel, step["action"], index)
        got = _shown(controls.items())
        got["comment"] = "zz note"
        before = _bytes(model)
        result = model.replace_step(sel, index, model.step_from_form(sel, step["action"], index, got), change_shared=True)
        assert isinstance(result, Done), (sel.key, result)
        lines = _lines_changed(before, _bytes(model))
        removed = [line for _, diff in lines for line in diff if line.startswith("- ")]
        added = [line for _, diff in lines for line in diff if line.startswith("+ ")]
        flow = any("{" in line for line in removed)                         # a step written on one line becomes a block: its own line changes
        assert len(lines) == 1 and (flow or (not removed and len(added) == 1 and "zz note" in added[0])), (sel.key, index, lines)
        model.undo()
        assert _bytes(model) == before


# -- the values a user must be able to write ----------------------------------------------------------------------------------------------------------------

LISTS = [[""], ["NA", ""], ["", "-"], ["a, b", " x ", '"q"', EMPTY_TOKEN, "two\nlines"], ["9999", "true", "null"], []]


@pytest.mark.parametrize("items", LISTS, ids=repr)
def test_a_list_keeps_every_value(items):
    assert parse_list(format_list(items)) == items


def test_the_empty_cell_is_shown_by_name_and_can_be_typed():
    assert format_list(["NA", ""]) == f"NA, {EMPTY_TOKEN}"
    assert parse_list(f"NA, {EMPTY_TOKEN}, -") == ["NA", "", "-"]
    assert parse_list("NA, ") == ["NA"]


@pytest.mark.parametrize("value", ["", " ", ", ", " x", '"', '"a"', "a b", "a, b", "NA"], ids=repr)
def test_a_single_step_text_keeps_every_value(value):
    assert parse_text(format_text(value)) == value
    assert coerce_param("string", False, format_text(value)) == value


def test_an_untouched_box_is_known_as_untouched_whatever_the_browser_does_to_it():
    folded = element_control("text", "one line\n")
    assert untouched(folded, as_browser(folded)) and not untouched(folded, "another")
    first = param_control("string", False, "\nx")
    assert untouched(first, as_browser(first))
    absent = param_control("enum", False, None, options=("a", "b"))
    assert as_browser(absent) == "" and untouched(absent, "")          # nothing is chosen for the user
    odd = element_control("choice", "gone", ("a", "b"))
    assert as_browser(odd) == "gone" and "gone" in odd.choices


def test_save_of_one_change_in_a_table_keeps_the_empty_cell(tmp_path):
    model = _open(tmp_path, write_source(tmp_path / "src", CLEAN))
    assert model.raw()["data_schemas"]["T"]["null_values"] == ["NA", ""]
    sel = model.selection("table:T")
    boxes = _element_boxes(model, sel)
    assert dict(boxes)["null_values"].shown == f"NA, {EMPTY_TOKEN}"
    got = _shown(boxes)
    got["null_values"] = f"NA, {EMPTY_TOKEN}, -"
    for change in model.changed_values(sel, got):
        model.set_value(sel, *change)
    assert model.raw()["data_schemas"]["T"]["null_values"] == ["NA", "", "-"]
    got["null_values"] = ""
    for change in model.changed_values(sel, got):
        model.set_value(sel, *change)
    assert model.raw()["data_schemas"]["T"]["null_values"] == []             # required: cleared is "none", not a missing key


# -- a value the box does not offer ----------------------------------------------------------------------------------------------------------------------------

UNKNOWN_STEPS = {
    "a column that is not there, in a list": {"action": "polars_sort", "by": ["sample_id", "gone"], "maintain_order": True},
    "a column that is not there, alone": {"action": "modif_filter", "column": "gone", "op": "ne", "value": "x", "na": "keep"},
    "a choice that is not offered": {"action": "modif_filter", "column": "sample_id", "op": "about", "value": "x", "na": "keep"},
}


@pytest.mark.parametrize("step", UNKNOWN_STEPS.values(), ids=UNKNOWN_STEPS.keys())
def test_a_step_value_the_box_does_not_offer_is_marked_and_kept(tmp_path, step):
    model = _open(tmp_path, write_source(tmp_path / "src", dict(CLEAN, t1=[step])))
    sel = model.selection("tier:schema:T:tier1")
    _, _, controls = model.step_controls(sel, step["action"], 0)
    value = "about" if step.get("op") == "about" else "gone"
    holding = [c for c in controls.values() if value in ([c.shown] if isinstance(c.shown, str) else c.shown)]
    assert len(holding) == 1, controls                                     # the box shows the value the recipe holds
    if holding[0].choices:                                                 # a list marks it; with no list (the columns are not known) it is a text box
        assert holding[0].choices[value] == f"{value} {NOT_IN_LIST if step.get('op') == 'about' else NOT_A_COLUMN}"
    else:
        assert model.columns_here(sel) == ()
    got = _shown(controls.items())
    got["comment"] = "zz note"
    assert isinstance(model.replace_step(sel, 0, model.step_from_form(sel, step["action"], 0, got), change_shared=True), Done)
    assert model.steps(sel)[0] == dict(step, comment="zz note")            # the comment only: the value the box does not know stays


def test_an_element_value_that_is_not_a_choice_is_marked_and_kept(tmp_path):
    source = write_source(tmp_path / "src", CLEAN)
    source.write_text(source.read_text().replace("from: c_final\n        mapping", "from: gone\n        mapping"))
    model = _open(tmp_path, source)
    sel = model.selection("plot:p")
    boxes = _element_boxes(model, sel)
    control = dict(boxes)["from"]
    assert as_browser(control) == "gone" and control.choices["gone"] == f"gone {NOT_IN_LIST}"
    before = _bytes(model)
    assert model.changed_values(sel, _shown(boxes)) == [] and _bytes(model) == before
    got = _shown(boxes)
    got["ui_label"] = "zz"
    for change in model.changed_values(sel, got):
        model.set_value(sel, *change)
    plot = model.raw()["analysis_groups"]["g"]["plots"]["p"]
    assert plot["ui_label"] == "zz" and plot["from"] == "gone"


def test_an_empty_value_in_a_chosen_list_is_shown_in_a_box_that_can_say_it():
    control = param_control("column_selector", True, ["a", ""], columns=("a", "b"))
    assert control.widget == "text" and control.shown == f"a, {EMPTY_TOKEN}"
    assert param_control("column_selector", True, ["a"], columns=("a", "b")).choices == {"a": "a", "b": "b"}


@pytest.mark.parametrize("widget,multi,value,extra", [
    ("column_selector", False, "gone", {"columns": ("a",)}), ("column_selector", True, ["a", "gone"], {"columns": ("a",)}),
    ("enum", False, "gone", {"options": ("a",)}), ("enum", True, ["a", "gone"], {"options": ("a",)}),
])
def test_every_list_marks_the_value_it_does_not_offer(widget, multi, value, extra):
    control = param_control(widget, multi, value, **extra)
    mark = NOT_A_COLUMN if widget == "column_selector" else NOT_IN_LIST
    assert control.choices["gone"] == f"gone {mark}" and control.choices["a"] == "a"
    assert untouched(control, as_browser(control))


def test_save_of_the_untouched_recipe_text_keeps_its_line_ends(tmp_path):
    model = _open(tmp_path, write_source(tmp_path / "src", CLEAN), edit_text_enabled=True)
    main = f"{model.session.recipe_id}.yaml"
    path = model.session.recipe_folder / main
    path.write_bytes(path.read_bytes().replace(b"\n", b"\r\n"))
    before = path.read_bytes()
    shown = dict(model.files())[main]
    assert model.replace_file(main, shown).what == "Nothing changed." and path.read_bytes() == before
    assert isinstance(model.replace_file(main, shown + "# a note\n"), Done)
    assert path.read_bytes() == before + b"# a note\r\n"
    assert not isinstance(model.replace_file(main, shown), Shared)


@pytest.mark.parametrize("action,param,typed,written", [
    ("polars_sample", "n", "2", 2), ("polars_sample", "fraction", "0.5", 0.5), ("polars_sample", "seed", "1", 1), ("polars_fill_null", "limit", "2", 2),
    ("polars_str_splitn", "n", "2", 2), ("polars_list_slice", "offset", "-2", -2), ("polars_list_slice", "length", "3", 3),
])
def test_a_number_typed_into_a_new_step_is_written_as_a_number(tmp_path, action, param, typed, written):
    model = _open(tmp_path, write_source(tmp_path / "src", CLEAN))
    sel = model.selection("tier:schema:T:tier1")
    value = model.step_from_form(sel, action, None, {param: typed})[param]
    assert value == written and type(value) is type(written)


@pytest.mark.parametrize("param", ["offset", "length"])
def test_a_column_name_typed_for_a_list_slice_is_written_as_text_and_runs(tmp_path, param):
    model = _open(tmp_path, write_source(tmp_path / "src", CLEAN))
    sel = model.selection("tier:schema:T:tier1")
    step = model.step_from_form(sel, "polars_list_slice", None, {"columns": ["x"], param: "start"})
    assert step[param] == "start"
    step = {"offset": 1, **step}                                      # offset is required: the case of length needs one
    frame = pl.LazyFrame({"x": [[5, 6, 7, 8]], "start": [2]})
    result = AVAILABLE_WRANGLING_ACTIONS["polars_list_slice"](frame, step).collect()["x"].to_list()
    assert result == ([[7, 8]] if param == "offset" else [[6, 7]])


@pytest.mark.parametrize("value", [[1], True, {"a": 1}])
def test_a_list_slice_still_refuses_what_is_neither_a_number_nor_a_column_name(value):
    step = {"action": "polars_list_slice", "columns": ["x"], "offset": value}
    with pytest.raises(TransformationError):
        AVAILABLE_WRANGLING_ACTIONS["polars_list_slice"](pl.LazyFrame({"x": [[5, 6]]}), step).collect()


@pytest.mark.parametrize("written,shown", [("0", '"0"'), ("true", '"true"'), ("2020-01-31", '"2020-01-31"'), (0, "0"), (0.5, "0.5"), (True, "true"), ("no hit", "no hit"), ("007", "007")])
def test_a_value_of_a_step_keeps_its_type_through_the_box(written, shown):
    """Item 660: without quotation marks a number is a number, with them a text; an untouched box is not read."""
    control = param_control("column_or_literal", False, written)
    assert control.shown == shown and untouched(control, as_browser(control))
    again = param_value(control, "column_or_literal", False, control.shown)
    assert again == written and type(again) is type(written)


@pytest.mark.parametrize("typed,value", [("0", 0), ("-2.5", -2.5), ('"0"', "0"), ("false", False), ("no", "no"), ("yes", "yes"), ("1.50", "1.50"), ("nan", "nan"),
                                         ("2020-01-31", datetime.date(2020, 1, 31)), ("2020-01-31 13:00:00", datetime.datetime(2020, 1, 31, 13)), (" 7 ", 7)])
def test_what_is_typed_as_the_value_of_a_step(typed, value):
    got = param_value(param_control("column_or_literal", False, None), "column_or_literal", False, typed)
    assert got == value and type(got) is type(value)
