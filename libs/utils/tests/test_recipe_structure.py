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


# ── The `from:` form (FROM-KEYWORD-FORMAT, slice S1; study sections 3 and 7.1) ─────────────────────────────

_RECIPE = """\
id: r
data_schemas:
  A:
    source: {type: tsv}
    input_fields: {sample_id: {type: String}}
    tier1: {steps: []}
    tier2:
      a_two:
        ui_label: A two
        from: A
        steps: !include r/a_two_steps.yaml
    tier3:
      a_three:
        ui_label: A three
        from: a_two
        steps: [{action: polars_head, n: 5}]
  B:
    source: {type: tsv}
    input_fields: {sample_id: {type: String}}
    tier1: {steps: []}
joins:
  J:
    from: [A, B]
    tier1:
      steps:
        - {action: polars_join, right_ingredient: B, 'on': [sample_id], how: left, maintain_order: left_right}
analysis_groups:
  g:
    ui_label: G
    plots:
      on_table: {ui_label: On table, from: J}
      on_t2: {ui_label: On T2, from: a_two}
      on_t3: {ui_label: On T3, from: a_three}
      also_t3: {ui_label: Also T3, from: a_three}
"""


def _write(tmp_path, text=_RECIPE):
    (tmp_path / "r").mkdir()
    (tmp_path / "r" / "a_two_steps.yaml").write_text("- {action: polars_head, n: 9}\n", encoding="utf-8")
    path = tmp_path / "r.yaml"
    path.write_text(text, encoding="utf-8")
    return str(path)


def test_a_plot_reads_the_node_its_from_names_and_the_table_of_that_node(tmp_path):
    structure = recipe_structure_of_file(_write(tmp_path))
    assert structure.left_out == ()
    assert structure.from_of("on_table") == "T1:J" and structure.table_of("on_table") == "J"
    assert structure.from_of("on_t2") == "T2:a_two" and structure.table_of("on_t2") == "A"
    assert structure.from_of("on_t3") == "T3:a_three" and structure.table_of("on_t3") == "A"
    assert structure.from_of("also_t3") == "T3:a_three"          # two plots read one named T3 (D-1466)
    assert structure.ingredients("J") == ["A", "B"]                # the from: of the join, the base first (D-1454)
    assert structure.from_of("nope") is None and structure.table_of("nope") is None


def test_the_lineage_of_a_plot_goes_through_the_named_places_it_reads(tmp_path):
    path = _write(tmp_path)
    steps = build_plot_lineage("on_t3", path)
    assert [(s["type"], s["schema_id"]) for s in steps] == [
        ("data_source", "A"), ("wrangling", "A"), ("wrangling", "a_two"), ("wrangling", "a_three"), ("plot_spec", "on_t3")]
    assert steps[2]["label"] == "a_two / T2: A two" and steps[2]["rel"] == "r/a_two_steps.yaml"
    assert steps[3]["label"] == "a_three / T3: A three" and steps[3]["rel"] == ""
    on_table = build_plot_lineage("on_table", path)
    assert [(s["type"], s["schema_id"]) for s in on_table] == [
        ("data_source", "A"), ("wrangling", "A"), ("data_source", "B"), ("wrangling", "B"), ("join", "J"), ("plot_spec", "on_table")]


def test_the_sibling_map_registers_each_named_place_by_its_file_or_its_id(tmp_path):
    path = _write(tmp_path)
    ctx = module.sibling_map(path, recipe_structure_of_file(path))
    assert ctx["r/a_two_steps.yaml"]["role"] == "place" and ctx["r/a_two_steps.yaml"]["tier"] == "tier2"
    assert ctx["r/a_two_steps.yaml"]["table"] == "A" and ctx["r/a_two_steps.yaml"]["schema_id"] == "a_two"
    assert ctx["a_three"]["role"] == "place" and ctx["a_three"]["tier"] == "tier3" and ctx["a_three"]["table"] == "A"


def test_a_recipe_in_the_old_form_has_the_old_places_left_out_and_never_crashes(tmp_path):
    old = (_RECIPE.replace("from: [A, B]", "ingredients: [A, B]")
                  .replace("on_t2: {ui_label: On T2, from: a_two}", "on_t2: {ui_label: On T2, target_dataset: A}")
                  .replace("also_t3: {ui_label: Also T3, from: a_three}", "also_t3: {ui_label: Also T3, from: A, tier3: {steps: []}}"))
    structure = recipe_structure_of_file(_write(tmp_path, old))
    paths = {problem.path for problem in structure.left_out}
    assert "joins.J.ingredients" in paths                                        # the old join form (F02 in the checker)
    assert "analysis_groups.g.plots.on_t2.target_dataset" in paths              # the old plot form
    assert "analysis_groups.g.plots.also_t3.tier3" in paths                     # a plot holds no steps (D-1426)
    assert structure.graph is not None and structure.from_of("on_t3") == "T3:a_three"
    assert structure.from_of("on_t2") is None and structure.from_of("also_t3") is None
    assert build_plot_lineage("on_t2", str(tmp_path / "r.yaml"), structure) == [
        {"step": 1, "type": "plot_spec", "schema_id": "on_t2", "label": "On T2", "rel": ""}]


def test_an_old_tier2_list_and_a_named_t3_that_reads_its_table_are_left_out(tmp_path):
    old = (_RECIPE.replace("from: a_two\n", "from: A\n")
                  .replace("    tier1: {steps: []}\njoins:", "    tier1: {steps: []}\n    tier2: {steps: []}\njoins:"))
    structure = recipe_structure_of_file(_write(tmp_path, old))
    paths = {problem.path for problem in structure.left_out}
    assert "data_schemas.A.tier3.a_three.from" in paths                          # D-1470: a named T3 reads a named T2 of its table
    assert "data_schemas.B.tier2" in paths                                       # the old form of a tier 2
    assert structure.from_of("on_t2") == "T2:a_two" and structure.from_of("on_t3") is None
