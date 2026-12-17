"""An advice of the recipe checker is shown and never blocks (JOIN-FLOAT-1, JOIN-SELF-1; Eve 2026-11-14: no silent error).

A recipe that gets an advice (J12 self-join on the same key, J13 float join key) still loads: it is not refused by
`validate_data_analysis_recipe` (HOME's gate and Blueprint's rules check), it stays in `available_data_analysis_recipes`,
and its advice is listed where the recipe problems are shown: HOME's recipe choice panel (`data_analysis_recipe_advices` of
the bootloader) and Blueprint's Validate result (`checker_advices`).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_checker_advice_visible.py -q
"""
import shutil
from pathlib import Path

import yaml

from app.shared.gate import checker_advices, validate_data_analysis_recipe
from app.src.bootloader import Bootloader
from app.tests.test_data_analysis_recipe_load_gate import _deployment, clean_launch_env  # noqa: F401
from app.tests.tiny_recipe import tiny_recipe, write_tiny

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


def test_a_recipe_with_an_advice_stays_available_and_its_advice_is_listed_for_home(tmp_path, monkeypatch):
    dep, root = _deployment(tmp_path)
    recipe = tiny_recipe("selfjoin")
    recipe["joins"] = {"AA": {"ui_label": "AA", "description": "A with itself.", "ingredients": [{"dataset_id": "A"}],
                              "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "A", "on": ["a"], "how": "left", "maintain_order": "left_right"}]}}}
    write_tiny(root / "data_analysis_recipes", recipe)
    write_tiny(root / "data_analysis_recipes", tiny_recipe("plain"))
    monkeypatch.setenv("SPARMVET_DEPLOYMENT", str(dep))

    b = Bootloader()

    assert sorted(b.available_data_analysis_recipes) == ["plain", "selfjoin"] and not b.rejected_data_analysis_recipes
    assert [t for t in b.data_analysis_recipe_advices["selfjoin"] if t.startswith("[J12]")]
    assert "plain" not in b.data_analysis_recipe_advices


def test_no_shipped_recipe_gets_a_join_advice():
    """The shipped recipes are written so that J12 and J13 do not fire on them. S12 (D-1380) is information about a table's own tier 2 that a join does not see, not a fault of
    the recipe: it may fire on a shipped recipe and is left out here."""
    files = [*(REPO / "testing" / "recipes").glob("*.yaml"),
             *(REPO / "assets" / "gallery_data").rglob("data_analysis_recipe.yaml")]
    assert files, "no shipped recipe found"
    found = {f.name: [a.problem[:6] for a in checker_advices(f) if not a.problem.startswith("[S12]")] for f in files}
    assert {name: codes for name, codes in found.items() if codes} == {}


# -- the display: the pure functions, and the screens that call them ------------------------------

def test_home_advice_entries_are_sorted_and_skip_empty():
    from app.shared.gate import home_advice_entries
    assert home_advice_entries({"b": ["x"], "a": ["y", "z"], "c": []}) == [("a", ["y", "z"]), ("b", ["x"])]
    assert home_advice_entries({}) == []


def test_validate_advice_entries_keep_heading_and_one_sentence_of_text_and_tip():
    from app.shared.gate import validate_advice_entries
    rows = validate_advice_entries([{"location": "joins.AA", "problem": "p", "tip": "t"},
                                    {"location": "q", "problem": "p2", "tip": None}])
    assert rows == [("Advice: joins.AA", "p. Fix: t"), ("Advice: q", "p2")]
    assert validate_advice_entries([]) == []


def test_home_recipe_choice_renders_the_advice_entries():
    """The advices are drawn by the notes under HOME's selector (recipe_gate_handlers.gate_notes, which follows the load gate),
    and the selector panel mounts that slot."""
    from app.handlers.recipe_gate_handlers import gate_notes
    html = str(gate_notes({}, {"r": ["[J12] a float join key. Fix: cast it"]}, None))
    assert "Advice (these recipes load and run)" in html and "[J12] a float join key" in html and ">r<" in html
    source = (REPO / "app" / "handlers" / "home_theater.py").read_text()
    assert 'ui.output_ui("recipe_gate_notes_ui")' in source


def test_blueprint_validate_renders_the_advice_entries():
    source = (REPO / "app" / "handlers" / "blueprint_handlers.py").read_text()
    assert "validate_advice_entries(result.get(\"advice_problems\"" in source and "*advice_rows," in source


def test_st12_the_order_advice_is_one_of_the_advices_shown_to_the_author_and_never_refuses(tmp_path):
    """DECIDED 4 (Eve, 2026-11-15): a position step after a step that does not fix the row order is advised, not refused."""
    from app.shared.gate import SHOWN_ADVICES
    assert "ST13" in SHOWN_ADVICES
    path = _recipe_with_float_key(tmp_path)
    assert all(not a.problem.startswith("[ST13]") for a in checker_advices(path))


def test_the_app_checker_catalogue_carries_the_removed_action_names():
    from app.shared.catalogues import checker_catalogs
    assert checker_catalogs()["old_action_names"]["polars_join_where"]["use"] == "modif_join_where"
