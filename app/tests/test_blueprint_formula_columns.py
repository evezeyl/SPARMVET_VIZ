"""BLUEPRINT: which boxes of a step form hold formulas, and which column names they are given (D-1790): those of the table BEFORE the step.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_formula_columns.py -q

# @deps
# consumes: app/blueprint/screen_model.py (formula_columns), app/blueprint/screen.py (step_fields, offering_columns)
# doc: .claude/design/spaces/BLUEPRINT.md (section 2.6)
# @end_deps
"""
from __future__ import annotations

import json

import pytest
from shiny import ui

from app.blueprint.screen import offering_columns, step_fields
from app.blueprint.screen_model import ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem
from app.tests.blueprint_recipe_fixture import CLEAN, JOIN_META, KEEP_ALL, write_source
from blueprint_arch.draft_session import DraftStore
from utils.step_words import Known

MADE = {"action": "polars_with_columns", "named_exprs": {"twice": "pl.col('score') * 2"}}


@pytest.fixture(scope="module")
def model(tmp_path_factory):
    folder = tmp_path_factory.mktemp("formula")
    store = DraftStore(folder / "bp")
    session = store.import_recipe(write_source(folder / "src", dict(CLEAN, t1=[KEEP_ALL, MADE])), name="Demo", copy_outside=True).session
    return ScreenModel(session, BlueprintSettings(folder / "bp", name_check=name_problem))


def _tier(model, ident):
    for node in model.tree():
        if node.kind == "tier":
            sel = model.selection(node.key)
            if sel.ident == ident:
                return sel
    raise AssertionError(ident)


def _names(model, sel, action, index):
    return {key: set(known.names) for key, known in model.formula_columns(sel, action, index).items()}


def test_the_formula_boxes_of_each_action(model):
    sel = _tier(model, "T")
    assert set(_names(model, sel, "polars_with_columns", None)) == {"named_exprs"}
    assert set(_names(model, sel, "polars_group_by", None)) == {"named_aggs"}
    assert set(_names(model, sel, "polars_remove", None)) == {"predicates"}
    assert _names(model, sel, "polars_sort", None) == {}
    assert _names(model, sel, "modif_join_where", None) == {}


def test_the_columns_are_those_before_the_step(model):
    sel = _tier(model, "T")
    new = _names(model, sel, "polars_with_columns", None)["named_exprs"]
    assert {"sample_id", "group", "score", "twice"} <= new
    changed = _names(model, sel, "polars_with_columns", 1)["named_exprs"]      # the step that makes `twice` does not see it
    assert "score" in changed and "twice" not in changed
    join = _tier(model, "C")
    assert model.steps(join)[0] == JOIN_META | {"on": ["sample_id"]}
    assert "country" not in _names(model, join, "polars_with_columns", 0)["named_exprs"]
    assert "country" in _names(model, join, "polars_with_columns", 1)["named_exprs"]


def test_the_box_of_the_form_carries_the_names(model):
    boxes = []

    def box(ns_id, label, control, **_):
        element = ui.div(id=ns_id)
        boxes.append(element)
        return element

    step_fields(model, _tier(model, "T"), "polars_with_columns", None, box)
    carried = {e.attrs["id"]: e.attrs.get("data-formula-columns") for e in boxes}
    assert "score" in json.loads(carried["sp_named_exprs"])
    assert [k for k, v in carried.items() if v] == ["sp_named_exprs"]


def test_no_names_no_list_and_partly_known_is_said():
    assert "data-formula-columns" not in offering_columns(ui.div(), Known((), False)).attrs
    partly = offering_columns(ui.div(), Known(("a",), False)).attrs
    assert partly["data-formula-more"] == "1"
    assert "data-formula-more" not in offering_columns(ui.div(), Known(("a",), True)).attrs
