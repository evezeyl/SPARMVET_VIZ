""""What HOME would say" builds the tables and draws the figures as HOME does when it opens a recipe (item 624, D-1133).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_home_opening.py -q

# @deps
# consumes: app/blueprint/screen_model.py, app/blueprint/preview_service.py, app/shared/opening_build.py
# @end_deps
"""
import pytest
import yaml

from app.blueprint.draft_reader import DraftTableReader
from app.blueprint.screen_model import ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem
from app.tests.blueprint_recipe_fixture import CLEAN, write_source
from blueprint_arch.draft_session import DraftStore

# bars with a y: the recipe check takes it, the plot engine cannot draw it (stat_count takes no y)
BAD_FIGURE = {"mapping": {"x": "group", "y": "score"}, "layers": [{"name": "plotnine_geom_bar", "params": {}}]}


def _model(tmp_path, change=None):
    store = DraftStore(tmp_path / "bp")
    source = write_source(tmp_path / "src", CLEAN)
    raw = yaml.safe_load(source.read_text())
    if change:
        change(raw)
        source.write_text(yaml.safe_dump(raw, sort_keys=False))
    session = store.import_recipe(source, name="Demo", copy_outside=True).session
    return ScreenModel(session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))


def _bad_figure(raw):
    next(iter(raw["analysis_groups"].values()))["plots"]["p"].update(BAD_FIGURE)


def test_a_figure_that_cannot_be_drawn_is_reported(tmp_path):
    model = _model(tmp_path, _bad_figure)
    assert not model.home_says().refused            # the gate alone does not see it
    model.check_opening()
    sentence, lines = model.opening_words()
    assert "1 problem" in sentence and any("'p'" in line for line in lines), (sentence, lines)


def test_a_correct_recipe_draws_and_the_progress_is_told(tmp_path):
    model = _model(tmp_path)
    seen = []
    model.check_opening(lambda *counts: seen.append(counts))
    sentence, lines = model.opening_words()
    assert "no problem" in sentence and lines == (), (sentence, lines)
    assert seen[-1][2] == seen[-1][3] == 1          # the one figure was gone through


def test_nothing_is_drawn_until_it_is_asked_for_and_a_change_makes_it_old(tmp_path, monkeypatch):
    model = _model(tmp_path)
    monkeypatch.setattr(model.preview_service, "opening", lambda progress=None: pytest.fail("drawn without being asked"))
    model.home_says()
    assert "not checked" in model.opening_words()[0]
    monkeypatch.undo()
    model.check_opening()
    model.add_step(next(model.selection(n.key) for n in model.tree() if n.kind == "tier"), {"action": "polars_head", "n": 2})
    assert "not checked" in model.opening_words()[0]


def test_a_recipe_home_refuses_is_not_drawn(tmp_path):
    model = _model(tmp_path, lambda raw: raw.update(data_engine="nothing"))
    model.check_opening()
    assert model.home_says().refused and "not drawn" in model.opening_words()[0]


def test_a_table_that_cannot_be_built_is_reported_as_home_reports_it(tmp_path):
    model = _model(tmp_path, lambda raw: raw["data_schemas"]["T"]["tier1"]["steps"].append({"action": "polars_cast", "columns": ["group"], "dtype": "Int64"}))
    model.check_opening()
    said = " ".join((model.home_says().text, model.opening_words()[0], *model.opening_words()[1]))
    assert "T" in said and ("problem" in said or "would not read" in said or "refuse" in said), said


def _data_file(model, table="T"):
    return DraftTableReader(model.session.recipe_file, model.session.data_folders).entries()[table].path


def test_a_changed_data_file_makes_the_figures_and_the_verdict_old(tmp_path):
    model = _model(tmp_path)
    model.check_opening()
    assert "no problem" in model.opening_words()[0] and not model.home_says().refused
    assert not model.home_says().data_problems
    data = _data_file(model)
    data.write_text("not\tthe\tcolumns\n1\t2\t3\n")          # no recipe file changes
    assert model.home_says().data_problems, model.home_says()
    assert "no problem" not in model.opening_words()[0]


def test_a_data_file_that_goes_away_or_comes_back_is_seen(tmp_path):
    model = _model(tmp_path)
    data = _data_file(model)
    text = data.read_text()
    data.unlink()
    assert model.home_says().data_problems
    data.write_text(text)
    assert not model.home_says().data_problems
    assert "not checked" in model.opening_words()[0]


def test_the_same_data_keeps_what_was_checked(tmp_path, monkeypatch):
    model = _model(tmp_path)
    model.check_opening()
    monkeypatch.setattr(model.check, "home_would_say", lambda path: pytest.fail("checked again although nothing changed"))
    assert "no problem" in model.opening_words()[0]


def test_the_ids_that_are_not_in_the_metadata_are_told_and_read_once(tmp_path, monkeypatch):
    model = _model(tmp_path)
    lines = model.metadata_id_lines()
    assert lines and "not in the metadata" in lines[0], lines
    monkeypatch.setattr(model.check, "metadata_id_lines", lambda path: pytest.fail("compared again although nothing changed"))
    assert model.metadata_id_lines() == lines


def test_no_ids_are_told_for_a_recipe_home_would_refuse(tmp_path, monkeypatch):
    model = _model(tmp_path, lambda raw: raw.update(data_engine="no-such-engine"))
    assert model.home_says().refused
    monkeypatch.setattr(model.check, "metadata_id_lines", lambda path: pytest.fail("asked for a refused recipe"))
    assert model.metadata_id_lines() == ()

