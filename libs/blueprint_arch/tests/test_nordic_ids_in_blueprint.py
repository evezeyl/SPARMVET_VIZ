"""D-1279, D-1286: BLUEPRINT makes and keeps ids with letters, and a graph node is one to one with its id.

- the node ids of the graph (the Mermaid text and the Cytoscape elements) came from `re.sub('[^A-Za-z0-9_]', '_')`: two schema ids that differ only in a Nordic letter (`t` + ae + `b` and `t` + a + `b`) were
  ONE node; now each id has its own node id (`utils.portable_names.ascii_token`);
- the forms that make a new id (a group, a plot, a branch of a table, join or plot, a new recipe) refuse and accept the same ids as the recipe check, through ONE function (`portable_names.slug_problem`):
  a plot id with a Nordic letter is accepted, a capital or a space or an emoji is refused with the sentence that names `snake_case`.

MUTATION index (broken once, the named test failed): B1 `_safe_node_id` back to `re.sub` -> test_two_schema_ids_that_differ_only_in_a_letter_are_two_nodes; B2 `slug_problem` accepts anything
-> test_the_one_definition_refuses_what_the_check_refuses; B3 `_validate_id` back to the ASCII regex -> test_create_plot_and_create_group_accept_the_nordic_letters.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/blueprint_arch/tests/test_nordic_ids_in_blueprint.py -q
"""
import pytest

from blueprint_arch.blueprint_mapper import BlueprintMapper
from blueprint_arch.data_analysis_recipe_navigator import generate_branch_plan
from blueprint_arch.group_plot_manager import create_group, create_plot
from utils import portable_names
from utils.recipe_check import check_recipe

AE, OE, AA = "æ", "ø", "å"


def _config(ids):
    return {"id": "r", "data_schemas": {tid: {"ui_label": tid, "tier1": {"steps": []}} for tid in ids}, "analysis_groups": {}}


def test_two_schema_ids_that_differ_only_in_a_letter_are_two_nodes():
    ids = ["t" + AE + "b", "t" + AA + "b", "t" + OE + "b", "tab"]
    mapper = BlueprintMapper(_config(ids))
    nodes = [mapper._safe_node_id(i) for i in ids]
    assert len(set(nodes)) == 4, nodes
    assert all(n.isascii() for n in nodes)
    text = mapper.generate_mermaid()
    for node in nodes:
        assert node in text, node


def test_a_schema_and_a_plot_that_differ_only_by_capitals_stay_two_nodes():
    """They are ids of two kinds (N02 only compares ids of one kind), so the node id keeps the capitals; lower-casing them made a join and a plot one node (found by test_blueprint_plot_open)."""
    mapper = BlueprintMapper(_config(["QA_Table"]))
    assert mapper._safe_node_id("QA_Table") != mapper._safe_node_id("qa_table")
    assert mapper._safe_node_id("amr_heatmap") == "amr_heatmap" and mapper._safe_node_id("XRay") == "X58XRay"


def test_the_cytoscape_elements_keep_two_such_schemas_apart():
    import json
    ids = ["t" + AE + "b", "t" + AA + "b"]
    elements = json.loads(BlueprintMapper(_config(ids)).generate_cy_elements())
    node_ids = [e["data"]["id"] for e in elements if "source" not in e.get("data", {})]
    assert len(node_ids) == len(set(node_ids)) and len(node_ids) >= 2, node_ids


@pytest.mark.parametrize("kind, good, bad", [
    ("plot", ["pl" + AE + OE + AA, "per_year", "a1", "my-plot"], ["Plot", "_x", "a b", "p\U0001f431", "con", "a" * 300]),
    ("table", ["Tab", "t" + AE + "b", "tab-1", "_x"], ["a b", "a.b", "p\U0001f431", "nul"]),
    ("recipe", ["r" + AA, "1_test", "my-recipe"], ["_x", "a b", "a.b", ""]),
])
def test_the_one_definition_refuses_what_the_check_refuses(kind, good, bad):
    for value in good:
        assert portable_names.slug_problem(value, kind) is None, (kind, value)
    for value in bad:
        problem = portable_names.slug_problem(value, kind)
        assert problem and ("snake_case" in problem if kind == "plot" else "may hold Latin letters" in problem), (kind, value, problem)


def test_a_new_group_id_is_free_text_like_the_check_says_d1305():
    for value in ["Quality Control", "Cat \U0001f431", "gr" + OE + "n", "Gr_1", "\u8d28\u91cf"]:
        assert portable_names.slug_problem(value, "group") is None, value
    for value in ["a/b", "a\\b", "a:b", "a*b", "a?b", 'a"b', "a<b", "a>b", "a|b", "a\x00b", "a\tb", "end ", "end.", "CON", "a" * 300, "", "  "]:
        assert portable_names.slug_problem(value, "group"), value


def test_the_plot_rule_is_the_check_rule_p03():
    """The form accepts a plot id exactly when the recipe check does not tell it P03 or N01."""
    base = {"id": "r", "spec_version": 1, "data_engine": "python-polars", "plot_engine": "python-plotnine"}
    for pid in ["pl" + AE, "Plot", "a b", "_x", "ok_1"]:
        raw = dict(base, analysis_groups={"g": {"ui_label": "G", "plots": {pid: {}}}})
        codes = {p.code for p in check_recipe(raw, "run", file_stem="r").problems}
        accepted = not (codes & {"P03", "N01"})
        assert accepted == (portable_names.slug_problem(pid, "plot") is None), pid


_MINIMAL = """\
data_schemas:
  sample:
    source:
      path: data.tsv
analysis_groups:
  GroupA:
    ui_label: "Group A"
    plots: {}
"""


def _recipe(tmp_path):
    path = tmp_path / "r.yaml"
    path.write_text(_MINIMAL, encoding="utf-8")
    return str(path)


def test_create_plot_and_create_group_accept_the_nordic_letters(tmp_path):
    path = _recipe(tmp_path)
    ok, message = create_group(path, "gr" + OE + "n", "Gr")
    assert ok, message
    ok, message = create_plot(path, "GroupA", "pl" + AE + OE + AA, "Plot", )
    assert ok, message
    raw = open(path, encoding="utf-8").read()
    assert "gr" + OE + "n" in raw and "pl" + AE + OE + AA in raw


@pytest.mark.parametrize("bad", ["Plot Name", "a/b", "p\U0001f431", "Big"])
def test_create_plot_and_create_group_refuse_what_the_check_refuses(tmp_path, bad):
    path = _recipe(tmp_path)
    ok, message = create_plot(path, "GroupA", bad, "x")
    assert not ok and ("snake_case" in message or "may hold Latin letters" in message)
    if bad == "a/b":     # a group id is free text (D-1305): only a character no file name can hold is refused
        ok, message = create_group(path, bad, "x")
        assert not ok and "no file name can hold" in message


def test_create_group_accepts_a_free_text_group_id_and_create_plot_still_refuses_a_plot_id_with_a_space(tmp_path):
    path = _recipe(tmp_path)
    ok, message = create_group(path, "Cat \U0001f431", "x")
    assert ok, message
    assert "Cat \U0001f431" in open(path, encoding="utf-8").read()
    ok, message = create_plot(path, "Cat \U0001f431", "a b", "x")
    assert not ok and "snake_case" in message


def test_a_branch_with_a_nordic_letter_in_the_new_id_is_planned_and_a_bad_one_refused(tmp_path):
    path = _recipe(tmp_path)
    ok = generate_branch_plan(path, "sample", "wrangling", "sample_" + AE)
    assert "may hold Latin letters" not in ok.get("error", ""), ok.get("error")
    refused = generate_branch_plan(path, "sample", "wrangling", "not an id")
    assert refused["ok"] is False and "may hold Latin letters" in refused["error"]
    refused = generate_branch_plan(path, "sample", "plot_spec", "Big")
    assert refused["ok"] is False and "snake_case" in refused["error"]
    assert portable_names.slug_problem("Tab", "table") is None and portable_names.slug_problem("my-recipe", "recipe") is None, "capitals and a hyphen are accepted where the check accepts them"


@pytest.mark.parametrize("schema_id", ["amr_heatmap", "T" + AE + "b", "t" + AA + "b", "Quality Control", "QA_Table", "X", "a-b"])
def test_the_click_on_a_node_finds_the_schema_the_graph_gave_the_node(schema_id):
    """The handler (`blueprint_handlers`) finds the schema of a clicked node by `node_id_of`, the same function the graph names its nodes with: for an ASCII id, a Nordic id and a group id with a space the two agree,
    and the handler holds no copy of the rule (a copy that drifts would make a click find no schema, with no message)."""
    from pathlib import Path
    import blueprint_arch.blueprint_mapper as mapper_module
    mapper = BlueprintMapper(_config([schema_id]))
    assert mapper._safe_node_id(schema_id) == mapper_module.node_id_of(schema_id)
    node_ids = [e["data"]["id"] for e in __import__("json").loads(mapper.generate_cy_elements()) if "source" not in e.get("data", {})]
    assert any(n.startswith(mapper_module.node_id_of(schema_id)) for n in node_ids), (schema_id, node_ids)
    handler = (Path(__file__).resolve().parents[3] / "app" / "handlers" / "blueprint_handlers.py").read_text(encoding="utf-8")
    assert "node_id_of(entry.get(\"schema_id\", \"\"))" in handler and "ascii_token" not in handler and "BlueprintMapper, node_id_of" in handler
