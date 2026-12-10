"""Edge cases of the structure and the plot lineage that moved to utils (BP-S21a): nothing is drawn from what is not a recipe, and nothing imports BLUEPRINT."""
import ast
from pathlib import Path

from utils import recipe_structure as module
from utils.recipe_structure import build_plot_lineage, recipe_structure, recipe_structure_of_file


def test_a_file_that_is_not_a_recipe_has_no_structure_and_no_lineage(tmp_path):
    bad = tmp_path / "bad.yaml"
    bad.write_text("a: [unclosed\n", encoding="utf-8")
    assert recipe_structure_of_file(str(bad)).graph is None
    assert build_plot_lineage("p", str(bad)) == []
    assert build_plot_lineage("p", str(tmp_path / "missing.yaml")) == []


def test_a_recipe_that_is_not_a_mapping_is_left_out_not_crashed():
    structure = recipe_structure(["a"])
    assert structure.graph is None and structure.left_out


def test_the_module_imports_no_domain_library():
    tree = ast.parse(Path(module.__file__).read_text(encoding="utf-8"))
    imported = {n.module.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.ImportFrom) and n.module}
    imported |= {a.name.split(".")[0] for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names}
    assert not imported & {"blueprint_arch", "transformer", "viz_factory", "ingestion", "connector", "app", "shiny"}
