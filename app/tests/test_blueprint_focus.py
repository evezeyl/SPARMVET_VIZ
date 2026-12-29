"""BLUEPRINT: the map reduced to one table or plot (BLUEPRINT-LINEAGE-FOCUS, D-1788), without Shiny.

What is tested (the design expects, before the run): the map keeps what is before or after the chosen table (from `utils.recipe_graph`), hides the rest and says how many tables, named places
and plots it hides; a branch that shares only the metadata is hidden; a table added after the focused one is kept; a deleted one ends the focus; a problem outside the focus is counted.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_focus.py -q

# @deps
# consumes: app/blueprint/map_panel.py, libs/utils/src/utils/lineage_layout.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
import copy

import yaml

from app.blueprint.map_panel import focus_words, map_view, outside_words
from app.tests.blueprint_recipe_fixture import CLEAN, recipe_text


def raw_recipe(**extra):
    """T (with t_clean) and the metadata; C joins them (c_clean, c_final, plot p). Added here: a table U that only shares the metadata with them, and its join D with the metadata."""
    raw = yaml.safe_load(recipe_text(**CLEAN))
    raw["data_schemas"]["U"] = dict(copy.deepcopy(raw["data_schemas"]["T"]), ui_label="U", tier2={})
    del raw["data_schemas"]["U"]["tier2"]
    raw["joins"]["D"] = {"ui_label": "D", "from": ["U", "metadata_schema"], "tier1": {"steps": []}}
    raw.update(extra)
    return raw


def ids(view):
    return {n["id"] for n in view.payload["nodes"]}


def test_the_whole_map_holds_everything_and_has_no_focus():
    view = map_view(raw_recipe())
    assert view.focus is None and not view.gone and {"T1:U", "T1:D", "T1:C", "P:p"} <= ids(view)


def test_a_branch_that_shares_only_the_metadata_is_hidden_and_counted():
    view = map_view(raw_recipe(), "T1:T")
    assert {"DS:T", "T1:T", "T1:C", "T2:t_clean", "T2:c_clean", "T3:c_final", "P:p"} <= ids(view)
    assert not {"T1:U", "T1:D", "DS:U"} & ids(view)
    assert (view.focus.tables, view.focus.places, view.focus.plots) == (2, 0, 0)
    words = focus_words(view.focus)
    assert words[0] == "Focus on table T: the map shows only what is before or after it." and words[1] == "Hidden on the map: 2 tables."
    assert len(words) == 2      # the metadata is not a hidden table


def test_the_map_is_laid_out_again_with_no_arrow_to_a_hidden_node():
    view = map_view(raw_recipe(), "T1:U")
    shown = ids(view)
    assert shown == {"DS:U", "T1:U", "T1:D"} and set(view.payload["layouts"][""]) == shown
    assert all(a in shown and b in shown for a, b in view.payload["edges"])
    assert all(set(g["nodes"]) <= shown and set(g["first_places"]) <= shown for g in view.payload["groups"])
    assert all(set(n["built_from"]) <= shown and set(n["around"]) <= shown for n in view.payload["nodes"])
    assert view.focus.plots == 1 and view.focus.places == 3


def test_a_table_after_the_focus_that_reads_a_hidden_one_is_said():
    raw = raw_recipe()
    raw["joins"]["E"] = {"ui_label": "E", "from": ["C", "D"], "tier1": {"steps": []}}
    view = map_view(raw, "T1:U")
    assert "T1:E" in ids(view) and "T1:C" not in ids(view)      # before C is not before or after U
    assert view.focus.hidden_inputs == ("C",) and "Hidden, but used by a later join: C." in focus_words(view.focus)
    assert map_view(raw_recipe(), "T1:U").focus.hidden_inputs == ()


def test_every_hidden_input_of_a_later_join_is_named():
    raw = raw_recipe()
    raw["joins"]["E"] = {"ui_label": "E", "from": ["U", "C", "T"], "tier1": {"steps": []}}
    words = focus_words(map_view(raw, "T1:D").focus)
    assert not any("later join" in line for line in words)      # nothing after D
    assert "Hidden, but used by a later join: T, C." in focus_words(map_view(raw, "T1:U").focus)


def test_the_view_knows_which_places_exist_so_that_an_ended_focus_line_can_go():
    assert "T1:U" in map_view(raw_recipe(), "T1:gone").present and "T1:gone" not in map_view(raw_recipe(), "T1:gone").present


def test_a_plot_and_a_named_place_can_be_focused():
    view = map_view(raw_recipe(), "P:p")
    assert {"P:p", "T3:c_final", "T1:T"} <= ids(view) and "T2:t_clean" not in ids(view)
    assert focus_words(view.focus)[0].startswith("Focus on plot p")
    named = map_view(raw_recipe(), "T2:t_clean")
    assert ids(named) == {"DS:T", "T1:T", "T2:t_clean"} and named.focus.name == "T clean"


def test_the_metadata_focus_shows_what_is_built_from_it():
    view = map_view(raw_recipe(), "T1:metadata_schema")
    assert {"T1:C", "T1:D"} <= ids(view) and "T1:T" not in ids(view)
    assert any("metadata is not drawn" in line for line in focus_words(view.focus))


def test_a_table_added_after_the_focused_one_is_shown():
    raw = raw_recipe()
    raw["joins"]["F"] = {"ui_label": "F", "from": ["T", "metadata_schema"], "tier1": {"steps": []}}
    assert "T1:F" in ids(map_view(raw, "T1:T"))


def test_a_focused_table_that_is_gone_ends_the_focus_and_shows_the_whole_map():
    view = map_view(raw_recipe(), "T1:gone")
    assert view.gone and view.focus is None and "T1:U" in ids(view)


def test_one_table_alone_hides_nothing():
    raw = raw_recipe()
    raw.pop("joins")
    raw.pop("metadata_schema")
    raw.pop("analysis_groups")
    raw["data_schemas"].pop("U")
    raw["data_schemas"]["T"].pop("tier2")
    view = map_view(raw, "T1:T")
    assert view.focus.tables == 0 and focus_words(view.focus)[1] == "Nothing is hidden."


def test_what_the_check_found_outside_the_focus_is_said():
    focus = map_view(raw_recipe(), "T1:T").focus
    problems = {"T1:U": {"errors": 2, "advices": 0}, "T1:D": {"errors": 0, "advices": 1}, "T1:T": {"errors": 5, "advices": 5}}
    assert outside_words(focus, problems) == "Outside the focus the check found 2 errors and 1 piece of information (see the Alerts panel)."
    assert outside_words(focus, {"T1:T": {"errors": 1, "advices": 0}}) == ""
