"""BLUEPRINT offers the palettes as a list, each with its number of colours, and keeps a name that is not in it (item 676).

# @deps
# consumes: app/blueprint/screen_model.py (element_controls, keys_part, save_part), app/blueprint/form_text.py (palette_control), app/shared/engines.py (PlotEngines.palettes)
# @end_deps

The deployment's palette is invented here.
"""
import pytest

from app.blueprint.screen_model import ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem
from app.shared.engines import PlotEngines
from app.tests import test_blueprint_screen_model as base

ENGINES = PlotEngines(palette_registry={"lab_three": ["#111111", "#222222", "#333333"]})


@pytest.fixture
def model(tmp_path):
    made = base._model(tmp_path)
    return ScreenModel(made.session, BlueprintSettings(tmp_path / "bp", name_check=name_problem, plot_engines=ENGINES))


def _selection(model, element):
    return next(sel for sel in (model.selection(node.key) for node in model.tree()) if sel is not None and sel.element == element)


def _box(model, sel):
    return next(control for field, control in model.element_controls(sel) if field.key == "palette")


def _save(model, sel, value):
    return model.save_part(model.keys_part(sel), {"palette": value})


def _written(model, sel):
    return (model._at(model.raw(), sel.path) or {}).get("palette")


@pytest.mark.parametrize("element", ["plot", "plot_defaults"])
def test_the_list_holds_each_palette_with_its_number_and_saving_writes_the_name(model, element):
    sel = _selection(model, element)
    box = _box(model, sel)
    assert box.widget == "select" and box.shown == ""
    assert box.choices["lab_three"] == "lab_three (3 colours)"
    assert box.choices["sparmvet_brand"] == "sparmvet_brand (6 colours)"
    assert box.choices["Dark2"] == "Dark2 (8 colours)"
    assert box.choices["viridis"] == "viridis (continuous, no fixed number of colours)"
    _save(model, sel, "lab_three")
    assert _written(model, sel) == "lab_three"
    assert _box(model, sel).shown == "lab_three"
    _save(model, sel, "")
    assert _written(model, sel) is None


def test_a_name_that_is_not_in_the_list_is_kept_and_shown_as_it_is(model):
    sel = _selection(model, "plot")
    model.write_values([(sel.path + ("palette",), "a_palette_of_elsewhere")], "write it")
    sel = _selection(model, "plot")
    box = _box(model, sel)
    assert box.shown == "a_palette_of_elsewhere"
    assert box.choices["a_palette_of_elsewhere"].startswith("a_palette_of_elsewhere (")
    before = model.raw()
    assert _save(model, sel, "a_palette_of_elsewhere").what == "Nothing changed."
    assert model.raw() == before and _written(model, sel) == "a_palette_of_elsewhere"


def test_without_deployment_engines_the_built_in_palettes_are_offered(tmp_path):
    made = base._model(tmp_path)
    box = _box(made, _selection(made, "plot"))
    assert "sparmvet_brand" in box.choices and "lab_three" not in box.choices
