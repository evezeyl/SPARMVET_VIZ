"""Which element an open form of BLUEPRINT belongs to (`app/blueprint/open_forms.py`), with every writer of a draft: the element is found where it is now, or not at all."""
import dataclasses
from pathlib import Path

import pytest

import transformer.actions  # noqa: F401
from app.blueprint.open_forms import Drawn, Held, mark, is_there
from app.blueprint.screen_model import Done, ScreenModel
from app.tests.blueprint_recipe_fixture import CLEAN, write_source
from app.tests.test_blueprint_column_offers import _model

A, B, C = {"action": "a", "n": 1}, {"action": "b"}, {"action": "c"}


@pytest.mark.parametrize("now, expected", [
    ([A, B, C], 1),                          # untouched
    ([B, A, C], 0),                          # moved: followed
    ([C, A, B], 2),
    ([A, {"action": "b", "x": 1}, C], None),  # changed
    ([A, C], None),                          # taken away
    ([A, C, {"action": "d"}], None),         # another element at the number
    ([A, B, B, C], None),                    # a second one like it: not told apart
    ([], None),
])
def test_an_element_is_found_where_it_is_now_or_not_at_all(now, expected):
    assert Held.of("k", [A, B, C], 1).found(now) == expected


def test_of_two_alike_elements_the_form_stays_on_the_same_one():
    held = Held.of("k", [A, B, B], 2)
    assert held.found([A, B, B]) == 2
    assert held.found([A, B]) is None, "which of the two was taken away is not known"
    assert held.found([B, A, B]) == 2 and held.found([B, B, A]) == 1
    first = Held.of("k", [B, B], 0)
    assert first.found([A, B, B]) == 1, "a step put above two equal steps must not move the form to the other one"
    assert Held.of("k", [B, B], 1).found([A, B, B]) == 2


def test_the_order_of_the_keys_does_not_matter_and_a_number_outside_holds_nothing():
    assert mark({"a": 1, "b": 2}) == mark({"b": 2, "a": 1}) and mark({"a": 1}) != mark({"a": "1"})
    assert Held.of("k", [A], 1) is None and Held.of("k", [A], -1) is None


KEY = "tier:schema:T:tier1"
NEW = {"action": "polars_head", "n": 3}


def _delete(m, sel):
    return m.delete_step(sel, 0)


def _up(m, sel):
    return m.move_step(sel, 1, 0)


def _add_before(m, sel):
    return m.add_step(sel, NEW, index=0)


def _replace_held(m, sel):
    return m.replace_step(sel, 1, dict(m.steps(sel)[1], descending=False))


def _recipe_text(m, sel):
    m.settings = dataclasses.replace(m.settings, edit_text_enabled=True)
    name, text = next((n, t) for n, t in m.files() if '"descending": true' in t)
    return m.replace_file(name, text.replace('"descending": true', '"descending": false'))


def _undo_of_an_add(m, sel):
    assert isinstance(m.add_step(sel, NEW, index=0), Done)
    return m.undo()


def _redo_of_an_add(m, sel):
    assert isinstance(m.add_step(sel, NEW, index=0), Done)
    m.undo()
    return m.redo()


@pytest.mark.parametrize("writer, expected", [
    (_delete, 0), (_up, 0), (_add_before, 2), (_replace_held, None), (_recipe_text, None), (_undo_of_an_add, 1), (_redo_of_an_add, 2)])
def test_every_writer_leaves_the_held_step_found_or_lost(tmp_path: Path, writer, expected):
    m = _model(tmp_path, write_source(tmp_path / "src", CLEAN))
    sel = m.selection(KEY)
    step = m.steps(sel)[1]
    held = Held.of(sel.key, m.steps(sel), 1)
    assert isinstance(writer(m, sel), Done)
    found = held.found(m.steps(sel))
    assert found == expected
    assert found is None or m.steps(sel)[found] == step


def test_another_window_that_writes_the_draft_is_seen_after_reread(tmp_path: Path):
    m = _model(tmp_path, write_source(tmp_path / "src", CLEAN))
    sel = m.selection(KEY)
    held = Held.of(sel.key, m.steps(sel), 1)
    other = ScreenModel(type(m.session)(m.session.folder), m.settings)
    assert isinstance(other.delete_step(other.selection(KEY), 0), Done)
    assert held.found(m.steps(sel)) == 1, "this window still holds what it read"
    m.session.reread()
    assert held.found(m.steps(sel)) == 0


def test_what_a_form_was_drawn_from_is_the_values_it_writes():
    raw = {"data_schemas": {"T": {"ui_label": "T", "source": {"type": "local_tsv"}}}}
    paths = [("data_schemas", "T", "ui_label"), ("data_schemas", "T", "description")]
    drawn = Drawn.of(raw, paths)
    assert Drawn.of({"data_schemas": {"T": {"ui_label": "T", "source": {}}}}, paths) == drawn            # another part of the element is not the form's
    assert Drawn.of({"data_schemas": {"T": {"ui_label": "U"}}}, paths) != drawn
    assert Drawn.of({"data_schemas": {"T": {"ui_label": "T", "description": None}}}, paths) != drawn      # an empty value is written; nothing was
    assert Drawn.of(raw, paths[:1]) != drawn                                                              # a form with other boxes is another form
    assert is_there(raw, ("data_schemas", "T")) and not is_there(raw, ("data_schemas", "U")) and not is_there(None, ("data_schemas",))
