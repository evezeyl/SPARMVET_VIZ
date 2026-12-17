"""BLUEPRINT screen, slice BP-S19: the map of the data and its link to the tree, without Shiny (design 3 "The map for navigation", D-1145, D-1149).

What is tested (the design expects, before the run):
- the data of the map is the shared layout of `utils.lineage_layout` for the shared lineage (not a second layout), with every node of the recipe and a position for each;
- every place of the recipe (`places_of`) is reachable from the map or from the tree, in every shipped recipe that BLUEPRINT can open; the tree has the places the map does not draw;
- a dot and its tree line are one selection: the key of a place and the place of a key are each other's opposite;
- an empty recipe, a recipe with no join, a draft with no plot, and a recipe that cannot be drawn each give plain words or a map, never an exception;
- "Show in the recipe text" finds the file that holds the tier.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_map_panel.py -q

# @deps
# consumes: app/blueprint/map_panel.py, app/blueprint/screen_model.py
# doc: .claude/design/spaces/BLUEPRINT.md (sections 3, 8.1)
# @end_deps
"""
from pathlib import Path

import pytest

from app.blueprint.map_panel import EMPTY_WORDS, file_of_selection, key_of_place, map_view, place_of_key
from app.blueprint.new_recipe_flow import UploadedFiles, create_session
from app.blueprint.scaffold import JoinChoice, TableChoice
from app.blueprint.screen_model import ScreenModel
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem
from blueprint_arch.draft_session import DraftStore, SessionRefused
from utils.declared_plans import declared_plan_book
from utils.lineage_data import lineage_of
from utils.lineage_layout import view_data
from utils.recipe_graph import build_graph, places_of

RECIPES = Path("testing/recipes")
SHIPPED = sorted(p for p in RECIPES.glob("*.yaml") if not p.name.endswith(".data.yaml"))


def _model(tmp_path, recipe: Path):
    store = DraftStore(tmp_path / "bp")
    session = store.import_recipe(recipe, name="R", copy_outside=True).session
    return ScreenModel(session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))


@pytest.fixture
def demo(tmp_path):
    return _model(tmp_path, RECIPES / "1_test_data_ST22_dummy.yaml")


def test_the_data_of_the_map_is_the_shared_layout_of_the_shared_lineage(demo):
    raw = demo.raw()
    expected = view_data(lineage_of(raw, declared_plan_book(build_graph(raw))))
    view = map_view(raw)
    assert view.problem == "" and view.payload == expected
    ids = {n["id"] for n in view.payload["nodes"]}
    assert set(view.payload["layouts"][""]) == ids                   # one position for every node: the shared layout placed them all
    assert {p for p in places_of(raw) if p.startswith("T3:")} <= ids


@pytest.mark.parametrize("recipe", SHIPPED, ids=lambda p: p.stem)
def test_every_place_is_reachable_from_the_map_or_the_tree(tmp_path, recipe):
    try:
        model = _model(tmp_path, recipe)
    except SessionRefused:
        pytest.skip(f"{recipe.name} is not a recipe BLUEPRINT opens")
    raw = model.raw()
    view = map_view(raw)
    drawn = {n["id"] for n in view.payload["nodes"] if n["choosable"]} if view.payload else set()
    on_tree = {n.key for n in model.tree()}
    for place in places_of(raw):
        key = key_of_place(model, place)
        reached = (place in drawn and key is not None) or (key is not None and key in on_tree)
        assert reached, f"{recipe.name}: {place} is on neither the map nor the tree"


def test_a_place_the_map_does_not_draw_is_still_in_the_tree(demo):
    raw = demo.raw()
    drawn = {n["id"] for n in map_view(raw).payload["nodes"]}
    hidden = [p for p in places_of(raw) if p not in drawn]
    assert hidden, "the demo recipe has tier 2 places without steps"
    assert all(key_of_place(demo, p) for p in hidden)


def test_a_dot_and_its_tree_line_are_one_selection(demo):
    seen = 0
    for node in demo.tree():
        if node.kind != "tier":
            continue
        place = place_of_key(demo, node.key)
        assert place is not None and key_of_place(demo, place) == node.key
        seen += 1
    assert seen > 40
    assert place_of_key(demo, "table:Summary") == "T1:Summary"       # a table stands for its tier 1
    assert place_of_key(demo, "join:QC_Reads_Anchor") == "T1:QC_Reads_Anchor"
    assert place_of_key(demo, "plot:miaou") == "T3:miaou"
    for key in ("info", "h:tables", "group:Results", "nope", ""):
        assert place_of_key(demo, key) is None
    for place in ("DS:Summary", "FIG:miaou", "T9:x", ""):
        assert key_of_place(demo, place) is None                     # a source file and a figure are shown on the map, never a place of the tree


def test_a_recipe_with_no_join_and_no_plot_has_a_map(tmp_path):
    up = UploadedFiles()
    up.add("isolates.tsv", ("isolate\tweight\n" + "".join(f"{i:03d}\t{i}\n" for i in range(1, 6))).encode())
    try:
        created = create_session(DraftStore(tmp_path / "bp"), "iso", "Isolates", [TableChoice(up.folder / "isolates.tsv", "isolate")], [])
        model = ScreenModel(created.session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))
    finally:
        up.close()
    assert not model.has_plot()
    view = map_view(model.raw())
    assert view.payload is not None and "T1:isolates" in {n["id"] for n in view.payload["nodes"]}
    assert key_of_place(model, "T1:isolates") == "tier:schema:isolates:tier1"


def test_the_recipe_that_has_no_join_is_drawn(tmp_path):
    model = _model(tmp_path, RECIPES / "3_test_no_joins.yaml")
    assert not model.raw().get("joins")
    assert map_view(model.raw()).payload is not None


@pytest.mark.parametrize("raw", [None, {}, {"id": "x"}, "text", []])
def test_an_empty_recipe_says_so_and_does_not_raise(raw):
    view = map_view(raw)
    assert view.payload is None and view.problem


def test_a_recipe_that_cannot_be_drawn_says_why(demo):
    raw = demo.raw()
    first_join = next(iter(raw["joins"].values()))
    first_join["ingredients"] = ["no_such_table"] + list(first_join.get("ingredients", []))[1:]
    view = map_view(raw)
    assert view.payload is None and view.problem.startswith("The map cannot be drawn")
    assert view.problem != EMPTY_WORDS


def test_show_in_the_recipe_text_opens_the_file_of_the_tier(demo):
    included = file_of_selection(demo, demo.selection("tier:schema:ResFinder:tier2"))
    assert included.endswith("ResFinder_wrangling_tier2.yaml")
    assert file_of_selection(demo, demo.selection("tier:schema:ResFinder:tier1")) != included
    assert file_of_selection(demo, demo.selection("info")) == f"{demo.session.recipe_id}.yaml"
    assert file_of_selection(demo, None) is None


def test_the_places_where_the_check_found_a_problem_are_marked_on_the_map(demo):
    from app.blueprint.map_panel import problem_places
    # no error; the count includes advices such as S12 (D-1380): the tier 2 of ResFinder changes its own result
    assert problem_places(demo) == {"T2:ResFinder": {"errors": 0, "advices": 1}}
    sel = demo.selection("tier:schema:Summary:tier1")
    demo.add_step(sel, {"action": "polars_no_such_action"})              # a step the registry does not know is one problem, at tier 1 of Summary
    assert demo.check_line().startswith("1 error")
    found = problem_places(demo)
    assert found == {"T2:ResFinder": {"errors": 0, "advices": 1}, "T1:Summary": {"errors": 1, "advices": 0}}                                    # counted once, not once for the table and again for its tier
    demo.undo()
    assert problem_places(demo) == {"T2:ResFinder": {"errors": 0, "advices": 1}}


def test_a_problem_in_a_plot_is_counted_at_its_place(demo):
    from app.blueprint.map_panel import problem_places
    sel = demo.selection("tier:plot:miaou:tier3")
    demo.add_step(sel, {"action": "polars_no_such_action"})
    # the count includes advices (BP-S19): the demo recipe carries the S12 advice (D-1380) at T2:ResFinder
    assert problem_places(demo) == {"T2:ResFinder": {"errors": 0, "advices": 1}, "T3:miaou": {"errors": 1, "advices": 0}}


def test_the_tree_counts_errors_and_information_apart(demo):
    # D-1405: the S12 advice is information (infos), not an error; an added bad step is an error
    node = {n.key: n for n in demo.tree()}["tier:schema:ResFinder:tier2"]
    assert (node.problems, node.infos) == (0, 1)
    demo.add_step(demo.selection("tier:schema:Summary:tier1"), {"action": "polars_no_such_action"})
    node = {n.key: n for n in demo.tree()}["tier:schema:Summary:tier1"]
    assert (node.problems, node.infos) == (1, 0)


def test_each_alerts_line_carries_the_key_of_the_place_that_fixes_it(demo):
    assert all(len(line) == 3 for line in demo.alert_lines())
    demo.add_step(demo.selection("tier:schema:Summary:tier1"), {"action": "polars_no_such_action"})
    lines = demo.alert_lines()
    errors = [line for line in lines if line[1] == "error"]
    assert len(errors) == 1 and errors[0][0].startswith("BLUEPRINT, error:")
    assert errors[0][2] == "tier:schema:Summary:tier1"
    assert demo.selection(errors[0][2]) is not None                                     # the screen can pick it
    assert all(key == "" or demo.selection(key) is not None for _, _, key in lines)      # a key is a place of the tree or nothing
    demo.undo()
    assert not [line for line in demo.alert_lines() if line[1] == "error"]
