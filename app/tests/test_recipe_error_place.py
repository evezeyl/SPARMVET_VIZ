"""A problem of a recipe says the file and the line, and shows no raw engine text (D-0342, D-0338): the recipe check, HOME's check of a chosen recipe,
the build of a table and BLUEPRINT's checks.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_error_place.py -q
"""
import re
import shutil
from pathlib import Path

import polars as pl
import pytest
import yaml

from app.blueprint.check_service import CheckService
from app.modules.home_data_check import check_data_analysis_recipe_data, validate_data_analysis_recipe_data
from app.modules.orchestrator import DataOrchestrator
from app.shared.catalogues import checker_catalogs
from app.shared.gate import checker_problems, validate_data_analysis_recipe
from utils.audit_copy import _differences
from utils.errors import SPARMVET_Error, TransformationError
from utils.recipe_check import check_recipe
from utils.recipe_factory import minimal_recipe
from utils.recipe_fault import copy_advice_for
from utils.recipe_loader import load_recipe
from utils.recipe_place import RecipeLines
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
    assert '"no_such_column" is not in the table at this step' in text, text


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
        assert '"no_such_column" is not in the table at this step' in str(exc), str(exc)
    else:
        raise AssertionError("the build of a wrong step did not fail")


def test_a_good_recipe_has_no_problem_and_no_place(tmp_path):
    path = make(tmp_path, [])
    assert validate_data_analysis_recipe(path, "run", True, name_check=None, correctable=path) == []


# -- every list of a recipe is counted from 1, as the line finder reads it -----------------------------------------------------

COUNTED = """id: r
spec_version: 1
data_engine: python-polars
plot_engine: python-plotnine
info: {ui_label: R, description: d, contact: c}
data_schemas:
  A:
    ui_label: A
    description: d
    source: {type: local_tsv}
    null_values: []
    strip: true
    input_fields: {v: {type: Float64}}
    tier1:
      steps:
        - {action: polars_sort, by: [v], maintain_order: true}
        - {action: polars_sort, by: [v], maintain_order: true, no_such_key: 1}  #@ data_schemas.A.tier1.steps[2].no_such_key
    tier2:
      t2:
        ui_label: T2
        from: A
        steps:
          - {action: polars_sort, by: [v], maintain_order: true}
          - {action: polars_sort, by: [v], maintain_order: true, no_such_key: 1}  #@ data_schemas.A.tier2.t2.steps[2].no_such_key
additional_datasets_schemas:
  L:
    ui_label: L
    description: d
    source: {type: local_tsv}
    null_values: []
    strip: true
    input_fields: {v: {type: Float64}}
    tier1:
      steps:
        - {action: polars_sort, by: [v], maintain_order: true}
        - {action: polars_sort, by: [v], maintain_order: true, no_such_key: 1}  #@ additional_datasets_schemas.L.tier1.steps[2].no_such_key
joins:
  J:
    ui_label: J
    description: d
    from:
      - A
      - no_such_table  #@ joins.J.from[2]
    tier1:
      steps:
        - {action: polars_sort, by: [v], maintain_order: true}
        - {action: polars_sort, by: [v], maintain_order: true, no_such_key: 1}  #@ joins.J.tier1.steps[2].no_such_key
plot_defaults:
  layers:
    - {name: plotnine_theme_bw}
    - {name: no_such_component}  #@ plot_defaults.layers[2].name
analysis_groups:
  g:
    ui_label: G
    description: d
    plots:
      p:
        ui_label: P
        description: d
        from: A
        mapping: {x: v}
        figure_remarks:
          - A good remark.
          - Cut (item  #@ analysis_groups.g.plots.p.figure_remarks[2]
        layers:
          - {name: plotnine_geom_point}
          - {name: no_such_component}  #@ analysis_groups.g.plots.p.layers[2].name
"""


def test_every_list_is_counted_from_1_and_the_line_is_that_of_the_item(tmp_path):
    """One fault in the SECOND item of each list: the checker's path says [2] and the line finder says the line of that item."""
    path = tmp_path / "r.yaml"
    path.write_text(COUNTED, encoding="utf-8")
    raw = load_recipe(path)[0]
    found = {p.path for p in check_recipe(raw, catalogs=checker_catalogs(), file_stem="r").problems}
    marked = {line.split("#@ ")[1]: number for number, line in enumerate(COUNTED.splitlines(), start=1) if "#@ " in line}
    assert set(marked) <= found, sorted(set(marked) - found) + sorted(found)
    lines = RecipeLines(path)
    for where, number in marked.items():
        assert lines.words(raw, where) == f"File r.yaml, line {number}", where
    assert not [p for p in found if re.search(r"\[0\]", p)], found


def test_the_loader_counts_a_list_item_from_1(tmp_path):
    path = tmp_path / "r.yaml"
    path.write_text("steps:\n  - {a: 1}\n  - {on: [x]}\n", encoding="utf-8")
    assert [p.path for p in load_recipe(path)[1]] == ["steps[2].True"]


def test_a_difference_of_an_audit_copy_counts_a_list_from_1():
    assert "x[2]" in _differences([["a"], ["b"]], [["a"], ["c", "d"]], "x")[0]


def test_a_missing_included_file_is_named_without_a_path_of_the_computer(tmp_path):
    (tmp_path / "r.yaml").write_text("a: !include gone/nope.yaml\n", encoding="utf-8")
    problem = load_recipe(tmp_path / "r.yaml")[1][0]
    assert problem.fix == "create gone/nope.yaml or correct the path", problem.fix
    (tmp_path / "out.yaml").write_text("a: !include /etc/hostname\n", encoding="utf-8")
    outside = load_recipe(tmp_path / "out.yaml")[1][0]
    assert str(tmp_path) not in outside.fix, outside.fix
    gone = load_recipe(tmp_path / "gone.yaml")[1][0]
    assert str(tmp_path) not in f"{gone.path} {gone.message} {gone.fix}"


# -- a join refused by its `validate` (D-0342: the build at the opening) -------------------------------------------------------

JOINED = """id: joined
spec_version: 1
data_engine: python-polars
plot_engine: python-plotnine
info: {ui_label: J, description: d, contact: c}
data_schemas:
  A:
    ui_label: A
    source: {type: local_tsv}
    null_values: []
    strip: false
    completion: {marker: A_not_in_original_data, meaning: no result for this entity}
    input_fields:
      sample_id: {type: String, is_entity_id: true}
      gene: {type: String}
    tier1: {steps: []}
additional_datasets_schemas:
  L:
    ui_label: L
    source: {type: local_tsv}
    null_values: []
    strip: false
    input_fields:
      gene: {type: String}
      label: {type: String}
    tier1: {steps: []}
joins:
  J:
    ui_label: J
    from: [A, L]
    tier1: !include steps.yaml
analysis_groups:
  g:
    ui_label: G
    plots:
      p:
        ui_label: P
        from: J
        mapping: {x: gene}
        layers:
          - {name: plotnine_geom_bar}
"""
SORT = "  - {action: polars_sort, by: [sample_id], maintain_order: true}\n"
JOIN_STEP = "  - {action: polars_join, right_ingredient: L, 'on': [gene], how: left, maintain_order: left_right, validate: 'm:1'}\n"
LATER = {
    "nothing after": "",
    "pivot": "  - {action: polars_pivot, 'on': [label], index: [sample_id], values: [gene], aggregate_function: first}\n",
    "sample": "  - {action: polars_sample, fraction: 0.5, seed: 1}\n",
    "describe": "  - {action: polars_describe}\n",
    "pivot with its own fault": "  - {action: polars_pivot, 'on': label, index: [sample_id], values: [gene], aggregate_function: first, maintain_order: true}\n",
}


def joined_recipe(tmp_path: Path, later: str) -> Path:
    (tmp_path / "joined.yaml").write_text(JOINED, encoding="utf-8")
    (tmp_path / "steps.yaml").write_text("steps:\n" + SORT + JOIN_STEP + LATER[later], encoding="utf-8")
    (tmp_path / "a.tsv").write_text("sample_id\tgene\ns1\tg1\ns2\tg2\n", encoding="utf-8")
    (tmp_path / "l.tsv").write_text("gene\tlabel\ng1\tx\ng1\ty\ng2\tz\n", encoding="utf-8")
    (tmp_path / "joined.data.yaml").write_text("recipe_id: joined\ntables:\n  A: {path: a.tsv}\n  L: {path: l.tsv}\n", encoding="utf-8")
    return tmp_path / "joined.yaml"


@pytest.mark.parametrize("later", list(LATER))
def test_a_refused_validate_says_the_join_step_its_line_and_the_repeated_key(tmp_path, later):
    joined_recipe(tmp_path, later)
    orchestrator = DataOrchestrator(tmp_path, allowed_data_folders=[tmp_path])
    with pytest.raises(TransformationError) as caught:
        orchestrator.materialize_tier1("joined", "J", tmp_path / "out.parquet")
    text = str(caught.value)
    assert "assembly step 2: polars_join with the second table 'L': validate 'm:1'" in text and "'g1'" in text, text
    assert "File steps.yaml, line 3 (included from joined.yaml, line 31) (joins.J.tier1.steps[2])" in text, text
    assert "did not fulfill" not in text and str(tmp_path) not in text, text


def test_two_refused_joins_each_say_their_step_and_line(tmp_path):
    joined_recipe(tmp_path, "nothing after")
    (tmp_path / "steps.yaml").write_text("steps:\n" + SORT + JOIN_STEP + JOIN_STEP, encoding="utf-8")
    orchestrator = DataOrchestrator(tmp_path, allowed_data_folders=[tmp_path])
    with pytest.raises(TransformationError) as caught:
        orchestrator.materialize_tier1("joined", "J", tmp_path / "out.parquet")
    text = str(caught.value)
    assert "assembly step 2:" in text and "assembly step 3:" in text, text
    assert "File steps.yaml, line 3 (included from joined.yaml, line 31) (joins.J.tier1.steps[2])" in text, text
    assert "File steps.yaml, line 4 (included from joined.yaml, line 31) (joins.J.tier1.steps[3])" in text, text


# -- a message that holds a line of the template is made again when the template changes ---------------------------------------

def test_the_kept_check_of_a_session_copy_is_made_again_when_the_template_changes(tmp_path):
    from app.src.bootloader import Bootloader
    template_dir, copy_dir = tmp_path / "template", tmp_path / "copy"
    template_dir.mkdir()
    template = make(template_dir, [{"action": "polars_sort", "by": ["x"], "maintain_order": True, "no_such_key": 1}])
    shutil.copytree(template_dir, copy_dir)
    boot = Bootloader.__new__(Bootloader)
    boot._recipe_scan_cache, boot._data_status_cache, boot._copy_gate_cache = {}, {}, {}
    boot.deployment_config, boot.flags, boot.allowed_data_folders = {}, {}, None
    boot._all_data_analysis_recipes = {"placed": str(template)}
    boot.available_data_analysis_recipes = {"placed": str(template)}
    boot.get_location = lambda key: template_dir

    def said() -> tuple:
        copy_file = str(copy_dir / "placed.yaml")
        return (" ".join(boot.copy_gate(copy_file, str(template))), " ".join(boot.data_status("placed", recipe_path=copy_file).other))

    for text in said():
        assert "steps.yaml, line 6 " in text and text.count("steps.yaml, line") == 1, text
    steps = template_dir / "steps.yaml"      # the included file of the template: comments move the key down
    steps.write_text("# a\n# b\n# c\n" + steps.read_text())
    for text in said():
        assert "steps.yaml, line 9 " in text, text


def test_the_kept_data_check_of_a_session_copy_is_made_again_when_the_template_changes(tmp_path):
    from types import SimpleNamespace
    from app.src.bootloader import Bootloader
    template_dir, copy_dir = tmp_path / "template", tmp_path / "copy"
    template_dir.mkdir()
    template = good_column_recipe(template_dir)
    shutil.copytree(template_dir, copy_dir)
    boot = Bootloader.__new__(Bootloader)
    boot._recipe_scan_cache, boot._data_status_cache, boot._copy_gate_cache = {}, {}, {}
    boot.deployment_config, boot.flags, boot.allowed_data_folders = {}, {}, [tmp_path]
    boot._all_data_analysis_recipes = {"placed": str(template)}
    boot.available_data_analysis_recipes = {"placed": str(template)}
    boot.get_location = lambda key: template_dir
    table = next(iter(load_data_analysis_recipe(template, require_plot=False).raw["data_schemas"]))
    files = {table: SimpleNamespace(path=copy_dir / "data.tsv", sha256="any", name="data.tsv", original_name="data.tsv")}

    def said() -> str:
        return repr(boot.data_status("placed", session_files=files, recipe_path=str(copy_dir / "placed.yaml")))

    assert "steps.yaml, line 2 " in said(), said()
    steps = template_dir / "steps.yaml"
    steps.write_text("# a\n# b\n# c\n" + steps.read_text())
    assert "steps.yaml, line 5 " in said(), said()


@pytest.mark.parametrize("session_panel", [True, False])
def test_a_date_read_from_text_in_a_session_copy_says_what_to_do(tmp_path, session_panel):
    """The refusal found by planning the steps (item 418) says, like the other advices, that the session runs its own copy of the recipe."""
    path = make(tmp_path, [])
    recipe = yaml.safe_load(path.read_text().replace("!include steps.yaml", "[]"))
    name, schema = next(iter(recipe["data_schemas"].items()))
    column = next(iter(schema["input_fields"]))
    schema["tier1"] = {"steps": []}
    schema["tier2"] = {"dated": {"ui_label": "Dated", "from": name, "steps": [
        {"action": "polars_cast", "columns": [column], "dtype": "String"}, {"action": "polars_cast", "columns": [column], "dtype": "Date"}]}}
    path.write_text(yaml.safe_dump(recipe, sort_keys=False), encoding="utf-8")

    def advice_of(session_copy: bool) -> str:
        check = check_data_analysis_recipe_data(path, with_ids=False, allowed_data_folders=[tmp_path], session_copy=session_copy, session_panel=session_panel)
        found = [p for p in check.problems if "cannot be built" in p.problem]
        assert found, [str(p) for p in check.problems]
        return str(found[0].tip)

    assert copy_advice_for(session_panel) in advice_of(True), advice_of(True)
    assert copy_advice_for(session_panel) not in advice_of(False)
