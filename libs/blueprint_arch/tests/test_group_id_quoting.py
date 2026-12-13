"""D-1305: a free-text group id that YAML must quote is found, written and kept.

A group is created, a plot is added to it, the plot is branched (the branch inserts a text block under the group's `plots:` line, found by the group key),
and the file is reloaded: the group keeps the same id and holds both plots.

MUTATION: `_line_key` returning the raw text of the line (the old `  <id>:` match) -> the quoted ids (yes, #tag, 123, quote) fail.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/blueprint_arch/tests/test_group_id_quoting.py -q
"""
import pytest
import yaml

from blueprint_arch.data_analysis_recipe_navigator import _insert_into_group_plots, generate_branch_plan
from blueprint_arch.group_plot_manager import create_group, create_plot

_MINIMAL = """\
data_schemas:
  sample:
    source:
      path: data.tsv
analysis_groups: {}
"""

IDS = ["Quality Control", "Cat \U0001f431", "yes", "no", "null", "on", "#tag", "- dash", "&anchor", "123", "it's", "!bang", "a  b"]


@pytest.mark.parametrize("gid", IDS)
def test_a_group_id_is_created_filled_branched_and_reloaded_with_the_same_id(tmp_path, gid):
    path = tmp_path / "r.yaml"
    path.write_text(_MINIMAL, encoding="utf-8")
    ok, message = create_group(str(path), gid, "Label")
    assert ok, message
    # a second group beside it, so that the lookup must pick the right one
    ok, message = create_group(str(path), "Other", "Other")
    assert ok, message
    ok, message = create_plot(str(path), gid, "p1", "Plot one")
    assert ok, message
    assert list(yaml.safe_load(path.read_text(encoding="utf-8").replace("!include", ""))["analysis_groups"]) == [gid, "Other"]
    plan = generate_branch_plan(str(path), "p1", "plot_spec", "p1_b")
    assert plan["ok"], plan["error"]
    path.write_text(plan["new_master_text"], encoding="utf-8")
    groups = yaml.safe_load(path.read_text(encoding="utf-8").replace("!include", ""))["analysis_groups"]
    assert list(groups) == [gid, "Other"]
    assert sorted(groups[gid]["plots"]) == ["p1", "p1_b"]
    assert not groups["Other"]["plots"]


def test_a_group_key_written_by_hand_in_any_style_is_found():
    for key in ("Quality Control", "'Quality Control'", '"Quality Control"', "'#tag'", '"yes"', "'a  b'"):
        raw = f"analysis_groups:\n  {key}:  # a note\n    ui_label: x\n    plots:\n      a: 1\n  Z:\n    plots: {{}}\n"
        gid = {"'#tag'": "#tag", '"yes"': "yes"}.get(key, "a  b" if key.startswith("'a  b'") else "Quality Control")
        out = _insert_into_group_plots(raw, gid, "      new: 2")
        assert out is not None, key
        assert out.index("new: 2") < out.index("  Z:"), key


def test_a_missing_group_is_not_found():
    raw = "analysis_groups:\n  A:\n    plots:\n      a: 1\n"
    assert _insert_into_group_plots(raw, "B", "      n: 1") is None
