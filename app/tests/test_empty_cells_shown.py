"""The warning about empty cells that the recipe does not call "no value" (D-1855) where the user meets it: the data check HOME and BLUEPRINT share and the
Alerts of the opening. It informs and refuses nothing. A recipe that names the empty text says nothing, and the app's own new recipes name it.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_empty_cells_shown.py -q
"""
import pytest

from utils.recipe_factory import minimal_recipe, minimal_schema, write_recipe
from utils.table_keys import ENGINE_CACHE_VERSION, clear_data_analysis_recipe_cache
from app.blueprint.check_service import CheckService
from app.blueprint.scaffold import TableChoice
from app.handlers.opening_handlers import empty_cell_lines
from app.modules.home_data_check import check_data_analysis_recipe_data
from app.modules.orchestrator import DataOrchestrator
from app.tests.test_id_completion_in_the_app import quiet

TEXT = "sample_id\tnote\tcountry\ns1\t\tNO\ns2\tx\t\n"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def staged(tmp_path, null_values):
    (tmp_path / "d").mkdir()
    (tmp_path / "d" / "t.tsv").write_text(TEXT)
    table = minimal_schema({"sample_id": "String", "note": "String", "country": "String"}, label="t", null_values=null_values)
    recipe = minimal_recipe("w", schemas={"T": table})
    write_recipe(tmp_path / "w.yaml", recipe, data={"T": "d/t.tsv"})
    return recipe


def said(warnings):
    return [w for w in warnings if "empty cells" in w]


def test_the_data_check_of_home_names_the_table_the_columns_and_the_counts(tmp_path):
    staged(tmp_path, [])
    check = quiet(check_data_analysis_recipe_data, tmp_path / "w.yaml")
    assert check.problems == []
    (line,) = said(check.warnings)
    assert "The table 'T'" in line and "note (1 cell)" in line and "country (1 cell)" in line and "null_values" in line


def test_the_data_check_of_blueprint_says_the_same(tmp_path):
    staged(tmp_path, [])
    check = quiet(CheckService(name_check=None).data_check, tmp_path / "w.yaml")
    assert check.problems == [] and len(said(check.warnings)) == 1


def test_a_recipe_that_names_the_empty_text_says_nothing(tmp_path):
    staged(tmp_path, [""])
    assert said(quiet(check_data_analysis_recipe_data, tmp_path / "w.yaml").warnings) == []


def test_the_alerts_of_the_opening_hold_one_line_per_table(tmp_path):
    recipe = staged(tmp_path, [])
    orchestrator = DataOrchestrator(tmp_path, example_base=tmp_path)
    faults = []
    lines = quiet(empty_cell_lines, orchestrator, "w", recipe, lambda *a: faults.append(a))
    assert faults == [] and len(lines) == 1 and "The table 'T'" in lines[0]


def test_the_recipes_the_app_writes_name_the_empty_text():
    assert minimal_schema({"a": "String"})["null_values"] == [""]
    assert TableChoice.__dataclass_fields__["null_values"].default == ("",)


def test_tables_stored_before_this_change_are_not_served():
    assert ENGINE_CACHE_VERSION == "9"
