"""The file and line of a place of a recipe (D-0342, `utils.recipe_place`): right line, inline and included; no line when it cannot be trusted."""
import copy
from pathlib import Path
from types import SimpleNamespace

import pytest

from utils.errors import FailedAt, TransformationError
from utils.recipe_loader import load_recipe
from utils.recipe_place import RecipeLines, add_place, step_path, with_place

MAIN = """\
data_schemas:
  Genes:
    input_fields:
      id: {type: String}
    tier1:
      steps:
        - action: polars_sort
          by: [id]
        - {action: polars_select, exprs: [id]}
  Other: !include other.yaml
  Dotted.name:
    tier1:
      steps:
        - action: polars_drop
          columns: [id]
"""
OTHER = """\
input_fields:
  id: {type: String}
tier1:
  steps: !include deeper/steps.yaml
"""
STEPS = """\
# the steps of the second table
- action: polars_drop
  columns: [id]
- action: polars_sort
  by: [missing]
"""


def recipe(tmp_path: Path, main: str = MAIN) -> Path:
    (tmp_path / "deeper").mkdir(exist_ok=True)
    (tmp_path / "other.yaml").write_text(OTHER)
    (tmp_path / "deeper" / "steps.yaml").write_text(STEPS)
    path = tmp_path / "demo.yaml"
    path.write_text(main)
    return path


def read(path: Path):
    return load_recipe(path)[0]


def test_an_inline_place_has_its_line(tmp_path):
    path = recipe(tmp_path)
    lines = RecipeLines(path)
    assert lines.words(read(path), "data_schemas.Genes.tier1.steps[1].by") == "File demo.yaml, line 8"
    assert lines.words(read(path), "data_schemas.Genes.tier1.steps[2].exprs") == "File demo.yaml, line 9"
    assert lines.words(read(path), "data_schemas.Genes.tier1.steps[2]") == "File demo.yaml, line 9"


def test_an_included_place_says_the_file_and_where_it_is_included(tmp_path):
    path = recipe(tmp_path)
    words = RecipeLines(path).words(read(path), "data_schemas.Other.tier1.steps[2].by")
    assert words == "File deeper/steps.yaml, line 5 (included from demo.yaml, line 10)"
    assert str(tmp_path) not in words


def test_a_key_that_holds_a_dot_is_found(tmp_path):
    path = recipe(tmp_path)
    assert RecipeLines(path).words(read(path), "data_schemas.Dotted.name.tier1.steps[1].columns") == "File demo.yaml, line 15"


def test_a_missing_last_key_gives_the_element_that_should_hold_it(tmp_path):
    path = recipe(tmp_path)
    assert RecipeLines(path).words(read(path), "data_schemas.Genes.tier1.steps[2].named_exprs") == "File demo.yaml, line 9"


def test_a_place_that_cannot_be_found_has_no_line(tmp_path):
    path = recipe(tmp_path)
    lines = RecipeLines(path)
    for where in ("check", "recipe", "file", "data_schemas.Nothing.tier1.steps[1]", "data_schemas.Genes.tier1.steps[9]"):
        assert lines.words(read(path), where) is None, where
    assert lines.suffix(read(path), None) is None


def test_a_file_changed_since_the_check_gives_no_wrong_line(tmp_path):
    path = recipe(tmp_path)
    checked = read(path)
    path.write_text(MAIN.replace("by: [id]", "by: [other]"))
    assert RecipeLines(path).words(checked, "data_schemas.Genes.tier1.steps[1].by") is None
    # a later step of a list whose earlier step changed: no line either (its position can no longer be trusted)
    assert RecipeLines(path).words(checked, "data_schemas.Genes.tier1.steps[2]") is None


@pytest.mark.parametrize("path_of", ["data_schemas.Genes.tier1.steps[1].by", "data_schemas.Genes.tier1.steps[2]", "data_schemas.Genes.tier1.steps[2].exprs"])
def test_a_step_put_before_in_the_file_gives_no_line_of_another_step(tmp_path, path_of):
    """The file now holds another step at the same position, with the same key and value: its line would be that of the other step."""
    path = recipe(tmp_path)
    checked = read(path)
    path.write_text(MAIN.replace("        - action: polars_sort\n", "        - action: polars_unique\n          by: [id]\n          exprs: [id]\n        - action: polars_sort\n"))
    assert RecipeLines(path).words(checked, path_of) is None


def test_a_step_appended_after_keeps_the_line_of_an_earlier_step(tmp_path):
    path = recipe(tmp_path)
    checked = read(path)
    path.write_text(MAIN.replace("exprs: [id]}\n", "exprs: [id]}\n        - {action: polars_unique}\n"))
    assert RecipeLines(path).words(checked, "data_schemas.Genes.tier1.steps[2]") == "File demo.yaml, line 9"


def test_add_place_says_every_step_an_error_names(tmp_path):
    path = recipe(tmp_path)
    error = TransformationError("two joins refused")
    error.failed_ats = [FailedAt("Genes", 1, 1), FailedAt("Genes", 1, 2)]
    add_place(error, RecipeLines(path), read(path))
    assert "File demo.yaml, line 7 (data_schemas.Genes.tier1.steps[1]); File demo.yaml, line 9 (data_schemas.Genes.tier1.steps[2])" in str(error)


def test_a_copy_that_differs_from_its_template_gives_no_line(tmp_path):
    template = recipe(tmp_path)
    copied = copy.deepcopy(read(template))
    copied["data_schemas"]["Genes"]["tier1"]["steps"][0]["by"] = ["nothing"]
    assert RecipeLines(template).words(copied, "data_schemas.Genes.tier1.steps[1]") is None


def test_a_file_that_is_gone_gives_no_line(tmp_path):
    path = recipe(tmp_path)
    checked = read(path)
    path.unlink()
    assert RecipeLines(path).words(checked, "data_schemas.Genes.tier1.steps[1]") is None


def test_nothing_is_read_until_a_place_is_asked(tmp_path):
    RecipeLines(tmp_path / "not_there.yaml")      # no error: nothing is opened


def test_the_path_of_a_step(tmp_path):
    raw = read(recipe(tmp_path))
    assert step_path(raw, "Genes", 1, 2) == "data_schemas.Genes.tier1.steps[2]"
    assert step_path(raw, "Unknown", 1, 1) is None
    assert step_path(raw, "no_such_place", 2, 1) is None


def test_the_sentence_has_the_plain_words_first():
    assert with_place("It fails", "File a.yaml, line 3 (x.y)") == "It fails. File a.yaml, line 3 (x.y)"
    assert with_place("It fails.\n", "F") == "It fails. F"


def test_add_place_reads_the_step_of_the_step_runner(tmp_path):
    path = recipe(tmp_path)
    error = TransformationError("step 2 failed")
    error.pipeline_error = SimpleNamespace(location="wrangling step 2")
    add_place(error, RecipeLines(path), read(path), "Genes")
    assert str(error) == "step 2 failed. File demo.yaml, line 9 (data_schemas.Genes.tier1.steps[2])"
    plain = TransformationError("no step")
    add_place(plain, RecipeLines(path), read(path), "Genes")
    assert str(plain) == "no step"
