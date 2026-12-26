"""A draft that chains joins (a joined table that reads a joined table, which the app refuses, F05): the map stays whole and the joined table carries the mark (items 605, 606).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_map_chained_joins.py -q

# @deps
# consumes: app/blueprint/map_panel.py, app/blueprint/screen_model.py
# @end_deps
"""
import copy

import pytest
import yaml

from app.blueprint.map_panel import map_view, problem_places
from app.blueprint.screen_model import ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.tests.blueprint_recipe_fixture import CLEAN, recipe_text, write_source
from app.modules.name_budget import name_problem
from blueprint_arch.draft_session import DraftStore

CASES = {
    "two chained joins": {"D": ["C", "T"]},
    "a chain of three": {"D": ["C", "T"], "E": ["D", "T"]},
    "a join that names itself": {"D": ["D", "T"]},
    "two joins that read each other": {"D": ["E", "T"], "E": ["D", "T"]},
}


def _joins(raw, added):
    for jid, listed in added.items():
        raw["joins"][jid] = {"ui_label": jid, "from": listed, "tier1": {"steps": []}}
    return raw


def _model(tmp_path, added):
    store = DraftStore(tmp_path / "bp")
    source = write_source(tmp_path / "src", CLEAN)
    raw = _joins(yaml.safe_load(source.read_text()), added)
    source.write_text(yaml.safe_dump(raw, sort_keys=False))
    session = store.import_recipe(source, name="Demo", copy_outside=True).session
    return ScreenModel(session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))


@pytest.mark.parametrize("case", CASES)
def test_the_whole_map_is_shown_and_the_joined_table_is_marked(tmp_path, case):
    added = CASES[case]
    model = _model(tmp_path, added)
    view = map_view(model.raw())
    assert view.payload is not None, view.problem
    drawn = {n["id"] for n in view.payload["nodes"]}
    assert {"T1:T", "T1:C", "P:p"} <= drawn and {f"T1:{jid}" for jid in added} <= drawn
    marked = problem_places(model)
    for jid in added:
        assert marked.get(f"T1:{jid}", {}).get("errors"), (case, marked)


def test_the_map_of_a_correct_recipe_is_unchanged():
    raw = yaml.safe_load(recipe_text(**CLEAN))
    before = copy.deepcopy(raw)
    view = map_view(raw)
    assert view.payload is not None and raw == before
