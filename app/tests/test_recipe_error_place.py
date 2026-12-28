"""A problem of a recipe says the file and the line, and shows no raw engine text (D-0342, D-0338): the recipe check, HOME's check of a chosen recipe,
the build of a table and BLUEPRINT's checks.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_error_place.py -q
"""
from pathlib import Path

import yaml

from app.blueprint.check_service import CheckService
from app.modules.home_data_check import validate_data_analysis_recipe_data
from app.modules.orchestrator import DataOrchestrator
from app.shared.gate import checker_problems, validate_data_analysis_recipe
from utils.errors import SPARMVET_Error
from utils.recipe_factory import minimal_recipe
from utils.table_keys import load_data_analysis_recipe

BAD_STEP = {"action": "polars_select", "exprs": ["sample_id", "phenotype"]}
RAW_WORDS = ("Resolved plan", "valid columns", "ColumnNotFoundError", "Traceback", "<--")


def make(tmp_path: Path, steps: list) -> Path:
    """A small recipe whose first table has the columns sample_id and value, with its data, and its tier-1 steps in an included file."""
    recipe = minimal_recipe("placed")
    name, schema = next(iter(recipe["data_schemas"].items()))
    schema["tier1"] = {"steps": "@steps"}
    path = tmp_path / "placed.yaml"
    path.write_text(yaml.safe_dump(recipe, sort_keys=False).replace("steps: '@steps'", "steps: !include steps.yaml"), encoding="utf-8")
    (tmp_path / "steps.yaml").write_text("# the steps\n" + yaml.safe_dump(steps, sort_keys=False), encoding="utf-8")
    columns = list(schema["input_fields"])
    (tmp_path / "data.tsv").write_text("\t".join(columns) + "\n" + "\t".join("1" for _ in columns) + "\n", encoding="utf-8")
    (tmp_path / "placed.data.yaml").write_text(f"recipe_id: placed\ntables:\n  {name}:\n    path: data.tsv\n", encoding="utf-8")
    return path


def missing_column_step(path: Path) -> list:
    name, schema = next(iter(load_data_analysis_recipe(path, require_plot=False).raw["data_schemas"].items()))
    return [{"action": "polars_select", "exprs": [next(iter(schema["input_fields"])), "no_such_column"]}]


def good_column_recipe(tmp_path: Path) -> Path:
    """The recipe of `make`, its included step naming a column that does not exist."""
    path = make(tmp_path, [{"action": "polars_sort", "by": ["x"]}])
    (tmp_path / "steps.yaml").write_text("# the steps\n" + yaml.safe_dump(missing_column_step(path), sort_keys=False), encoding="utf-8")
    return path


def check_text(text: str) -> None:
    assert "steps.yaml, line " in text and "(included from placed.yaml, line " in text, text
    assert not any(word in text for word in RAW_WORDS), text
    assert str(Path.home()) not in text and "/tmp/" not in text, text


def test_the_data_check_names_the_line_of_the_step_and_no_plan(tmp_path):
    problems = validate_data_analysis_recipe_data(good_column_recipe(tmp_path))
    assert problems
    text = str(problems[0])
    check_text(text)
    assert "'no_such_column' is not in the table at this step" in text, text


def test_the_recipe_check_names_the_line_of_a_wrong_key(tmp_path):
    path = make(tmp_path, [{"action": "polars_sort", "by": ["x"], "no_such_key": 1}])
    problems = checker_problems(path, "run", True, correctable=path)
    assert problems
    assert "steps.yaml, line " in str(problems[0]), str(problems[0])
    assert checker_problems(path, "run", True)[0].place is None


def test_blueprint_says_the_line_and_keeps_it_out_of_the_message(tmp_path):
    path = make(tmp_path, [{"action": "polars_sort", "by": ["x"], "no_such_key": 1}])
    finding = CheckService(name_check=None).build_check(path).errors[0]
    assert "steps.yaml, line " in finding.text()
    assert "line" not in finding.message and str(tmp_path) not in finding.text()


def test_the_build_of_a_table_names_the_line_of_the_step_and_no_plan(tmp_path):
    path = good_column_recipe(tmp_path)
    orchestrator = DataOrchestrator(tmp_path, allowed_data_folders=[tmp_path])
    table = next(iter(load_data_analysis_recipe(path, require_plot=False).raw["data_schemas"]))
    try:
        orchestrator.materialize_tier1("placed", table, tmp_path / "out.parquet")
    except SPARMVET_Error as exc:
        check_text(str(exc))
        assert "'no_such_column' is not in the table at this step" in str(exc), str(exc)
    else:
        raise AssertionError("the build of a wrong step did not fail")


def test_a_good_recipe_has_no_problem_and_no_place(tmp_path):
    path = make(tmp_path, [])
    assert validate_data_analysis_recipe(path, "run", True, name_check=None, correctable=path) == []
