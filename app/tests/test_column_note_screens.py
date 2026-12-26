"""The screens' part of the explanations of columns (items 645, 649): the one renderer, BLUEPRINT's box of a step and its notes of a preview, the Gallery's table.

The page script and what a user sees are tried in the browser (`test_column_notes_browser.py`).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_column_note_screens.py -q
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pytest
from shiny import reactive

from app.blueprint.form_text import as_browser
from app.blueprint.screen_model import Done, ScreenModel
from app.blueprint.settings import BlueprintSettings
import app.handlers.home_theater as home_theater
from app.modules.data_analysis_recipe_validator import DataStatus
from app.modules.gallery_examples import example_column_notes
from app.modules.session_data import SessionFile
from app.modules.name_budget import name_problem
from app.shared import column_note_view
from blueprint_arch.draft_session import DraftStore
from utils.strict_yaml import load_no_shortcuts

from app.tests.blueprint_recipe_fixture import CLEAN, write_source
from app.tests.home_harness import Home, ViewWorld

ROOT = Path(__file__).resolve().parents[2]
HOSTILE = 'Value "a" <b> & more'


def test_a_column_without_an_explanation_is_its_plain_name_and_one_with_it_can_be_focused():
    assert column_note_view.header("v", []) == "v"
    shown = str(column_note_view.header("v", ["first", "second"]))
    assert 'tabindex="0"' in shown and 'data-column-note="first&#10;second"' in shown and ">v</span>" in shown


def test_the_words_of_a_recipe_are_text_and_never_html():
    made = column_note_view.header_html("<v>", [HOSTILE])
    assert "<b>" not in made and "<v>" not in made and "&lt;v&gt;" in made and "&quot;a&quot;" in made
    assert column_note_view.header_html("<v>", []) == "&lt;v&gt;"


def test_a_grid_gets_the_texts_by_column_name_and_no_column_without_one():
    shown = column_note_view.grid_map("home_data_preview", {"v": ["a", "b"], "w": []})
    assert shown.attrs["data-column-notes-for"] == "home_data_preview"
    assert json.loads(shown.attrs["data-column-notes"]) == {"v": "a\nb"}


def test_the_page_loads_the_script_that_shows_the_box():
    assert '_versioned("/column_notes.js")' in (ROOT / "app/src/ui.py").read_text(encoding="utf-8")
    script = (ROOT / "app/src/www/column_notes.js").read_text(encoding="utf-8")
    for event in ("mouseover", "focusin", "focusout", "Escape"):
        assert event in script


@pytest.fixture
def model(tmp_path):
    store = DraftStore(tmp_path / "bp")
    session = store.import_recipe(write_source(tmp_path / "src", CLEAN), name="Demo", copy_outside=True).session
    return ScreenModel(session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))


def _first_tier(model):
    return next(model.selection(n.key) for n in model.tree() if n.kind == "tier")


def _shown(controls):
    return {key: as_browser(control) for key, control in controls.items()}


def test_the_box_of_a_step_writes_the_explanations_and_an_untouched_box_writes_nothing(model):
    sel = _first_tier(model)
    action = model.steps(sel)[1]["action"]
    _form, _step, controls = model.step_controls(sel, action, 1)
    assert controls["column_descriptions"].shown == ""
    assert model.step_from_form(sel, action, 1, _shown(controls)) == model.steps(sel)[1]

    made = model.step_from_form(sel, action, 1, _shown(controls) | {"column_descriptions": "{sample_id: The isolate}"})
    assert made["column_descriptions"] == {"sample_id": "The isolate"}
    assert isinstance(model.replace_step(sel, 1, made), Done)
    _form, _step, held = model.step_controls(sel, action, 1)
    assert "sample_id: The isolate" in held["column_descriptions"].shown
    emptied = model.step_from_form(sel, action, 1, _shown(held) | {"column_descriptions": "  "})
    assert "column_descriptions" not in emptied


def test_the_preview_of_a_table_after_some_steps_says_nothing_of_a_later_step(model):
    sel = _first_tier(model)
    action = model.steps(sel)[1]["action"]
    _form, _step, controls = model.step_controls(sel, action, 1)
    made = model.step_from_form(sel, action, 1, _shown(controls) | {"column_descriptions": "{sample_id: Said by step 2}"})
    assert isinstance(model.replace_step(sel, 1, made), Done)
    node = f"T1:{sel.ident}"
    assert "Said by step 2" in model.column_notes_at(node)["sample_id"]
    assert "Said by step 2" not in model.column_notes_at(node, sel=sel, after=1).get("sample_id", [])
    assert "Said by step 2" in model.column_notes_at(node, sel=sel, after=2)["sample_id"]
    assert "column_descriptions" in model.steps(sel)[1], "the draft is read from a copy"


def test_the_table_of_a_gallery_example_has_the_lines_of_the_table_its_plot_reads():
    raw = load_no_shortcuts((ROOT / "assets/gallery_data/bar_simple/data_analysis_recipe.yaml").read_text(encoding="utf-8"))
    notes = example_column_notes(raw)
    assert notes and all(any(line.startswith("From the file of ") for line in lines) for lines in notes.values())
    raw["analysis_groups"] = {}
    assert example_column_notes(raw) == {}


@pytest.mark.parametrize("view, mode", [("SRC", "exploration"), ("T1", "exploration"), ("T3", "exploration"), ("T3", "audit")])
def test_home_sends_the_explanations_of_the_table_it_shows(tmp_path, monkeypatch, view, mode):
    """The data preview's headers: the file of the source table, a tier, the table a plot reads, and in Audit mode the item shown."""
    world = ViewWorld(tmp_path)
    world.write_view_recipe()
    home = Home(world, monkeypatch, view=view, mode=mode, subtab="subtab_p_table", flags=("interactivity_enabled", "t3_sandbox_enabled"))
    home.cfg.raw_config["data_schemas"]["T"]["input_fields"]["score"]["description"] = "Points of the sample"
    with reactive.isolate():
        sent = json.loads(home.outputs["home_column_notes_ui"]().attrs["data-column-notes"])
    assert "Points of the sample" in sent["score"], f"{view} {mode}: {sent}"
    assert "Points of the sample" not in sent["group"]


@pytest.mark.parametrize("column, said", [("score", True), ("group", False)])
def test_the_filter_form_shows_the_lines_of_the_chosen_column_and_of_no_other(tmp_path, monkeypatch, column, said):
    """The lines under the control that chooses the column of a filter (`filter_type_ui`)."""
    world = ViewWorld(tmp_path)
    world.write_view_recipe()
    home = Home(world, monkeypatch, view="T1", subtab="subtab_p_table")
    home.cfg.raw_config["data_schemas"]["T"]["input_fields"]["score"]["description"] = "Points of the sample"
    home.filter_handlers(monkeypatch)
    home.inputs["fb_col"] = column
    with reactive.isolate():
        drawn = str(home.outputs["filter_type_ui"]())
    assert f"{column} holds" in drawn
    assert ("Points of the sample" in drawn) is said, drawn


def test_the_headers_of_a_held_file_carry_the_explanations_of_that_file(tmp_path, monkeypatch):
    """The files a session holds while the recipe waits for the others: their headers have the lines of their own table."""
    world = ViewWorld(tmp_path)
    world.write_view_recipe()
    home = Home(world, monkeypatch, view="T3", subtab="subtab_p_table")
    home.cfg.raw_config["data_schemas"]["T"]["input_fields"]["score"]["description"] = "Points of the sample"
    held = SessionFile(path=world.data_file, rel="data/T.tsv", sha256="", original_name="points.tsv")
    monkeypatch.setattr(world.orch, "session_files", lambda recipe_id: {"T": held})
    monkeypatch.setattr(home_theater, "view_data_status", lambda *a: DataStatus(other=("M is missing",)))
    with reactive.isolate():
        drawn = str(home.outputs["dynamic_tabs"]())
    assert 'id="home_held_files"' in drawn and "points.tsv" in drawn
    marked = {name: note for note, name in re.findall(r'data-column-note="([^"]*)"[^>]*>([^<]*)<', drawn)}
    assert marked == {"sample_id": "From the file of T.", "group": "From the file of T.", "score": "Points of the sample&#10;From the file of T."}
