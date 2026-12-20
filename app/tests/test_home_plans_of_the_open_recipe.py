"""HOME's plan of the open recipe (`_recipe_plans`, `app/handlers/home_theater.py`): made once for the same recipe and data, made again when the recipe or a data file changes, and never raises for
a recipe that is not there, cannot be read or is not open (task CLINE-LOST-PROMISES, part C; the old test pulled the function out of `define_server` by its syntax tree: this one reaches it as the
real HOME hands it to the lineage handlers, `Home.lineage_kw["recipe_plans"]`, with no seam in the source).

What is promised (docstring of `_recipe_plans`): "Composed once per recipe, files and data ... None when the recipe cannot be drawn ... A `PlanComposerBug` is not that case: it is notified and raised
again" (`plan_composer.plan_book_for_the_gate`: no recipe open, a recipe that cannot be read or drawn, a file that cannot be read give None, never an exception in a handler).
All tests pin that promise; none pins a sentence.

Mutation index (each seen failing, see the handoff): HP1 the plan is composed at every call (no memory); HP2 the memory key leaves the data out; HP3 the memory key leaves the files of the recipe out;
HP4 `_recipe_plans` does not go through the gate that turns "no plan possible" into None.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_home_plans_of_the_open_recipe.py -q
"""
from unittest import mock

import pytest

import app.handlers.home_theater as home_theater
from app.modules.plan_composer import PlanComposerBug
from app.tests.home_harness import Home, ViewWorld
from utils.plan_book import PlanBook
from utils.table_keys import clear_data_analysis_recipe_cache


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


@pytest.fixture
def world(tmp_path):
    return ViewWorld(tmp_path)


def plans_of(home: Home):
    return home.lineage_kw["recipe_plans"]


def counting(monkeypatch):
    """`compose_plan_book` as HOME calls it, counted; the real composer still runs."""
    calls = []
    real = home_theater.compose_plan_book

    def counted(orchestrator, recipe_id, loaded, *args, **kwargs):
        calls.append(recipe_id)
        return real(orchestrator, recipe_id, loaded, *args, **kwargs)
    monkeypatch.setattr(home_theater, "compose_plan_book", counted)
    return calls


def edit_recipe(world, old: str, new: str) -> None:
    path = world.data_analysis_recipes_dir / "tiny.yaml"
    text = path.read_text()
    assert text.count(old) == 1, "the edit changes one thing of the recipe"
    path.write_text(text.replace(old, new))


def test_the_plan_is_made_once_for_the_same_recipe_and_data_and_it_is_a_plan_of_the_recipe(world, monkeypatch):
    calls = counting(monkeypatch)
    home = Home(world, monkeypatch)
    first = plans_of(home)()
    assert isinstance(first, PlanBook) and first.has("T1:T", 0) and first.has("P:p_join", 0), "a plan with a place for the tables and the plots of the recipe"
    assert plans_of(home)() is first and plans_of(home)() is first and calls == ["tiny"], "asked three times, composed once"


def test_the_plan_is_made_again_when_a_data_file_changes(world, monkeypatch):
    calls = counting(monkeypatch)
    home = Home(world, monkeypatch)
    first = plans_of(home)()
    world.write_data("sample_id\tgroup\tscore\ns1\tA\t1\ns2\tA\t2\n")
    clear_data_analysis_recipe_cache()
    second = plans_of(home)()
    assert second is not first and calls == ["tiny", "tiny"], "another data file, another composition"
    assert plans_of(home)() is second and calls == ["tiny", "tiny"], "and once for the new data"


def test_the_plan_is_made_again_when_a_file_of_the_recipe_changes_and_shows_the_change(world, monkeypatch):
    calls = counting(monkeypatch)
    home = Home(world, monkeypatch)
    first = plans_of(home)()
    assert first.get("T1:T", 0).names == ("sample_id", "group", "score", "T_not_in_original_data")
    edit_recipe(world, "      group: {original_name: group, type: String, ui_label: Group}\n", "      group: {original_name: group, type: String, ui_label: Group}\n      site: {original_name: group, type: String, ui_label: Site}\n")
    second = plans_of(home)()
    assert second is not first and calls == ["tiny", "tiny"], "another recipe, another composition"
    assert "site" in second.get("T1:T", 0).names and "site" not in first.get("T1:T", 0).names, "the new plan is the plan of the recipe as it is now, not the old one"


def test_a_file_of_the_recipe_written_again_with_the_same_text_composes_nothing_again(world, monkeypatch):
    """Edge: nothing to do. The memory is of the content of the files."""
    calls = counting(monkeypatch)
    home = Home(world, monkeypatch)
    first = plans_of(home)()
    path = world.data_analysis_recipes_dir / "tiny.yaml"
    path.write_text(path.read_text())
    assert plans_of(home)() is first and calls == ["tiny"]


def test_with_no_recipe_open_the_plan_is_none_and_nothing_raises_or_is_composed(world, monkeypatch):
    """Edge: empty input. The selector reports the empty choice: HOME has no recipe to ask about."""
    calls = counting(monkeypatch)
    home = Home(world, monkeypatch, inputs={"data_analysis_recipe_id": ""})
    assert plans_of(home)() is None and calls == []
    assert not [m for kind, m in home.notes if kind == "error"], "no recipe is no error of the app: nothing is told"


def test_a_recipe_that_cannot_be_read_gives_none_and_never_raises(world, monkeypatch):
    """Edge: a damaged input and the thing removed."""
    home = Home(world, monkeypatch)
    path = world.data_analysis_recipes_dir / "tiny.yaml"
    path.write_text("id: tiny\ndata_schemas: [this is not a recipe\n")
    clear_data_analysis_recipe_cache()
    assert plans_of(home)() is None, "a damaged file"
    path.unlink()
    clear_data_analysis_recipe_cache()
    assert plans_of(home)() is None, "a file that is gone"


def test_a_bug_of_the_composer_is_told_and_raised_never_given_as_no_plan(world, monkeypatch):
    """The one case that does raise, by the same promise: a bug of the app is not "cannot tell" (the notice is the Alerts line of an error)."""
    home = Home(world, monkeypatch)
    with mock.patch.object(home_theater, "compose_plan_book", side_effect=PlanComposerBug("a place was not composed")):
        with pytest.raises(PlanComposerBug):
            plans_of(home)()
    errors = [m for kind, m in home.notes if kind == "error"]
    assert len(errors) == 1 and "error of the app" in errors[0] and "not of your recipe" in errors[0]
