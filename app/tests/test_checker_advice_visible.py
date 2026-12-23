"""An advice of the recipe checker never blocks, is told to the recipe's author in BLUEPRINT and is not shown in HOME (JOIN-FLOAT-1, JOIN-SELF-1; Eve 2026-12-23).

For each of the advice codes (`SHOWN_ADVICES`): HOME's gate notes and the bootloader say nothing of it, and BLUEPRINT tells it: a line in its Alerts panel, the mark "i" in the
tree where the finding has a place, and once the line that HOME does not show it. "What HOME would say" does not list it.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_checker_advice_visible.py -q

# @deps
# consumes: app/blueprint/screen_model.py (ScreenModel.alert_lines, ADVICE_NOTE), app/blueprint/check_service.py, app/handlers/recipe_gate_handlers.py (gate_notes), app/src/bootloader.py
# doc: .claude/design/spaces/HOME.md, .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
import shutil
from pathlib import Path

import pytest

from app.blueprint.check_service import CheckService
from app.blueprint.screen_model import ADVICE_NOTE, ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.handlers.recipe_gate_handlers import gate_notes
from app.modules.name_budget import name_problem
from app.shared.gate import SHOWN_ADVICES, checker_advices, validate_data_analysis_recipe
from app.src.bootloader import Bootloader
from app.tests.test_data_analysis_recipe_load_gate import _deployment, clean_launch_env  # noqa: F401
from app.tests.test_advice_one_sentence import RECIPES
from app.tests.tiny_recipe import tiny_recipe, write_tiny
from blueprint_arch.draft_session import DraftStore

REPO = Path(__file__).resolve().parents[2]
RECIPE = REPO / "testing" / "recipes" / "figshare_integration"


def _recipe_with_float_key(tmp_path) -> Path:
    """The shipped figshare recipe, copied, with the key (the sample id, the first field) of its three tables declared Float64 (as it was before JOIN-FLOAT-1)."""
    shutil.copy(RECIPE.with_suffix(".yaml"), tmp_path / "figshare_integration.yaml")
    shutil.copytree(RECIPE, tmp_path / "figshare_integration")
    for name in ("fg_metadata_input_fields.yaml", "fg_genotypes_input_fields.yaml", "fg_phenotypes_input_fields.yaml"):
        path = tmp_path / "figshare_integration" / "input_fields" / name
        path.write_text(path.read_text().replace("type: String", "type: Float64", 1))
    return tmp_path / "figshare_integration.yaml"


def test_a_shipped_recipe_with_a_float_key_is_advised_j13_and_refused_only_by_e03(tmp_path):
    """The key is the sample id (is_entity_id): a number there is refused by E03 (D-0225). J13 itself stays an advice and refuses nothing."""
    path = _recipe_with_float_key(tmp_path)
    problems = validate_data_analysis_recipe(path, name_check=None)
    assert problems and all(p.problem.startswith("[E03]") for p in problems), "only E03 refuses; the advice J13 does not"
    assert all("Float64" in p.problem and "Suggestion:" in p.tip for p in problems)
    advices = checker_advices(path)
    assert advices and all(a.problem.startswith("[J13]") for a in advices)
    assert "text type" in advices[0].tip and "001" in advices[0].problem


def test_the_shipped_recipe_has_no_advice():
    assert checker_advices(RECIPE.with_suffix(".yaml")) == []


def test_a_recipe_with_an_advice_stays_available_and_home_says_nothing_of_it(tmp_path, monkeypatch):
    dep, root = _deployment(tmp_path)
    recipe = tiny_recipe("selfjoin")
    recipe["joins"] = {"AA": {"ui_label": "AA", "description": "A with itself.", "from": ["A"],
                              "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "A", "on": ["a"], "how": "left", "maintain_order": "left_right"}]}}}
    path = write_tiny(root / "data_analysis_recipes", recipe)
    assert [a for a in checker_advices(path) if a.problem.startswith("[J12]")]      # the recipe really has one
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))

    b = Bootloader()

    assert sorted(b.available_data_analysis_recipes) == ["selfjoin"] and not b.rejected_data_analysis_recipes
    html = str(gate_notes(b.rejected_data_analysis_recipes, None))
    assert "J12" not in html and "Advice" not in html


# -- BLUEPRINT tells every advice code to the person who opens the recipe -------------------------

def _model(tmp_path, path) -> ScreenModel:
    session = DraftStore(tmp_path / "bp").import_recipe(path, name="Demo", copy_outside=True).session
    return ScreenModel(session, BlueprintSettings(tmp_path / "bp", edit_text_enabled=False, name_check=name_problem))


@pytest.mark.parametrize("code", sorted(SHOWN_ADVICES))
def test_blueprint_tells_every_advice_that_home_no_longer_shows(tmp_path, code):
    source = write_tiny(tmp_path / "src", RECIPES[code], name="t.yaml")
    model = _model(tmp_path, source)
    lines = model.alert_lines()
    mine = [(text, kind, key) for text, kind, key in lines if code in text]
    assert mine and all(kind == "warning" for _, kind, _ in mine), lines
    assert all(key for _, _, key in mine), mine                                    # each opens its place
    assert [text for text, _, _ in lines].count(f"BLUEPRINT: {ADVICE_NOTE}") == 1
    assert any(node.infos for node in model.tree()), "no i mark in the tree"
    assert not any(code in w for w in model.home_says().warnings)


def test_a_recipe_without_advice_has_no_line_about_home(tmp_path):
    recipe = tiny_recipe("t")
    recipe["info"]["contact"] = "the lab"
    model = _model(tmp_path, write_tiny(tmp_path / "src", recipe, name="t.yaml"))
    assert not [f for f in model.report().findings if f.severity != "error"]
    assert not any(ADVICE_NOTE in text for text, _, _ in model.alert_lines())


def test_no_shipped_recipe_gets_a_join_advice():
    """The shipped recipes are written so that J12 and J13 do not fire on them. S12 (D-1380) is information about a table's own tier 2 that a join does not see, not a fault of
    the recipe: it may fire on a shipped recipe and is left out here."""
    files = [*(REPO / "testing" / "recipes").glob("*.yaml"),
             *(REPO / "assets" / "gallery_data").rglob("data_analysis_recipe.yaml")]
    assert files, "no shipped recipe found"
    found = {f.name: [a.problem[:6] for a in checker_advices(f) if not a.problem.startswith("[S12]")] for f in files}
    assert {name: codes for name, codes in found.items() if codes} == {}


def test_st12_the_order_advice_is_one_of_the_advices_shown_to_the_author_and_never_refuses(tmp_path):
    """DECIDED 4 (Eve, 2026-11-15): a position step after a step that does not fix the row order is advised, not refused."""
    from app.shared.gate import SHOWN_ADVICES
    assert "ST13" in SHOWN_ADVICES
    path = _recipe_with_float_key(tmp_path)
    assert all(not a.problem.startswith("[ST13]") for a in checker_advices(path))


def test_the_app_checker_catalogue_carries_the_removed_action_names():
    from app.shared.catalogues import checker_catalogs
    assert checker_catalogs()["old_action_names"]["polars_join_where"]["use"] == "modif_join_where"
