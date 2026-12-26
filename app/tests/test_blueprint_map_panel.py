"""BLUEPRINT screen, slice BP-S19: the map of the data and its link to the tree, without Shiny (design 3 "The map for navigation", D-1145, D-1149).

What is tested (the design expects, before the run):
- the data of the map is the shared layout of `utils.lineage_layout` for the shared lineage (not a second layout), with every node of the recipe and a position for each;
- every place of the recipe (`places_of`) is reachable from the tree (and from the map, once the shared lineage layout knows a plot node: slice S5); the tree has the places the map does not draw;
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
from types import SimpleNamespace

import pytest

from app.tests.blueprint_recipe_fixture import CLEAN, write_source

from app.blueprint.map_panel import EMPTY_WORDS, file_of_selection, key_of_place, map_view, place_of_key
from app.blueprint.new_recipe_flow import UploadedFiles, create_session
from app.blueprint.scaffold import JoinChoice, TableChoice
from app.blueprint.screen_model import STEP_MARK, ScreenModel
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
    return _model(tmp_path, write_source(tmp_path / "src", CLEAN))


def test_the_data_of_the_map_is_the_shared_layout_of_the_shared_lineage(demo):
    raw = demo.raw()
    expected = view_data(lineage_of(raw, declared_plan_book(build_graph(raw))))
    view = map_view(raw)
    assert view.problem == "" and view.payload == expected
    ids = {n["id"] for n in view.payload["nodes"]}
    assert set(view.payload["layouts"][""]) == ids                   # one position for every node: the shared layout placed them all
    assert {p for p in places_of(raw) if p.startswith("T3:")} <= ids


def test_the_rows_of_blueprints_map_are_17_apart(demo):
    """HOME's map has its own, wider rows (`HOME_DY`, room for the "shown" mark); a change for HOME does not move BLUEPRINT's map."""
    columns = {}
    for x, y in map_view(demo.raw()).payload["layouts"][""].values():
        columns.setdefault(x, []).append(y)
    steps = [b - a for ys in columns.values() for a, b in zip(sorted(ys), sorted(ys)[1:])]
    assert steps and min(steps) == 17 and all(step % 17 == 0 for step in steps), steps


def test_a_map_that_cannot_be_laid_out_says_so_in_plain_words_and_does_not_raise(demo):
    view = map_view(demo.raw())
    assert view.payload is not None or view.problem.startswith("The map cannot be drawn")


def test_every_place_of_the_recipe_is_reachable_from_the_tree(demo):
    raw = demo.raw()
    on_tree = {n.key for n in demo.tree()}
    places = places_of(raw)
    assert {"T1:T", "T1:C", "T2:t_clean", "T2:c_clean", "T3:c_final"} <= set(places)
    for place in places:
        key = key_of_place(demo, place)
        assert key is not None and key in on_tree, f"{place} is not on the tree"


@pytest.mark.parametrize("recipe", SHIPPED, ids=lambda p: p.stem)
def test_every_place_of_every_shipped_recipe_is_reachable_from_the_tree(tmp_path, recipe):
    try:
        model = _model(tmp_path, recipe)
    except SessionRefused:
        pytest.skip(f"{recipe.name} is not a recipe BLUEPRINT opens")
    on_tree = {n.key for n in model.tree()}
    for place in places_of(model.raw()):
        key = key_of_place(model, place)
        assert key is not None and key in on_tree, f"{recipe.name}: {place} is not on the tree"


def test_a_dot_and_its_tree_line_are_one_selection(demo):
    seen = 0
    for node in demo.tree():
        if node.kind != "tier":
            continue
        place = place_of_key(demo, node.key)
        assert place is not None and key_of_place(demo, place) == node.key
        seen += 1
    assert seen == 6                                                  # tier 1 of T, metadata and C, two named T2, one named T3, and nothing for the plot
    assert place_of_key(demo, "table:T") == "T1:T"                    # a table stands for its tier 1
    assert place_of_key(demo, "join:C") == "T1:C"
    assert place_of_key(demo, "plot:p") == "T3:c_final"               # a plot has no place of its own: it stands for the place its `from:` names
    for key in ("info", "h:tables", "group:g", "nope", ""):
        assert place_of_key(demo, key) is None
    for place in ("DS:T", "P:p", "T9:x", ""):
        assert key_of_place(demo, place) is None                      # a source file and a figure are shown on the map, never a place of the tree


def test_a_recipe_with_no_join_and_no_plot_has_a_map(tmp_path):
    up = UploadedFiles()
    up.add("isolates.tsv", ("isolate\tweight\n" + "".join(f"{i:03d}\t{i}\n" for i in range(1, 6))).encode())
    try:
        created = create_session(DraftStore(tmp_path / "bp"), "iso", "Isolates", [TableChoice(up.folder / "isolates.tsv", "isolate")])
        model = ScreenModel(created.session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))
    finally:
        up.close()
    assert not model.has_plot()
    view = map_view(model.raw())
    assert view.payload is not None and "T1:isolates" in {n["id"] for n in view.payload["nodes"]}
    assert key_of_place(model, "T1:isolates") == "tier:schema:isolates:tier1"


@pytest.mark.parametrize("raw", [None, {}, {"id": "x"}, "text", []])
def test_an_empty_recipe_says_so_and_does_not_raise(raw):
    view = map_view(raw)
    assert view.payload is None and view.problem


def test_a_recipe_that_cannot_be_drawn_says_why(demo):
    raw = demo.raw()
    raw["joins"]["C"]["from"] = ["no_such_table", "metadata_schema"]
    view = map_view(raw)
    assert view.payload is None and view.problem.startswith("The map cannot be drawn")
    assert view.problem != EMPTY_WORDS


def test_show_in_the_recipe_text_opens_the_file_of_the_named_place(demo):
    sel = demo.selection("tier:schema:T:tier1")
    made = demo.branch(sel, "new_t2", new_id="t_head", label="T head", steps=[{"action": "polars_head", "n": 2}])
    assert made.__class__.__name__ == "Done"
    included = file_of_selection(demo, demo.selection("tier:named_t2:t_head:tier2"))
    assert included.endswith("t_head.yaml") and included != f"{demo.session.recipe_id}.yaml"   # the fragment that holds the whole place
    assert file_of_selection(demo, demo.selection("tier:schema:T:tier1")) != included
    assert file_of_selection(demo, demo.selection("info")) == f"{demo.session.recipe_id}.yaml"
    assert file_of_selection(demo, None) is None


def test_the_places_where_the_check_found_a_problem_are_marked_on_the_map(demo):
    from app.blueprint.map_panel import problem_places
    before = problem_places(demo)
    assert all(v["errors"] == 0 for v in before.values())             # advices only (I02, S04, J03 ...): "i", never "!"
    sel = demo.selection("tier:schema:T:tier1")
    demo.add_step(sel, {"action": "polars_no_such_action"})              # a step the registry does not know is one problem, at tier 1 of T
    assert demo.check_line().startswith("1 error")
    found = problem_places(demo)
    assert found["T1:T"]["errors"] == 1 and sum(v["errors"] for v in found.values()) == 1              # counted once, not once for the table and again for its tier
    demo.undo()
    assert problem_places(demo) == before


def test_a_problem_in_a_named_place_is_counted_at_that_place_and_not_at_its_table(demo):
    from app.blueprint.map_panel import problem_places
    demo.add_step(demo.selection("tier:named_t3:c_final:tier3"), {"action": "polars_no_such_action"})
    found = problem_places(demo)
    assert found["T3:c_final"]["errors"] == 1
    assert found.get("T1:C", {"errors": 0})["errors"] == 0 and found.get("T1:T", {"errors": 0})["errors"] == 0


def test_a_plot_that_reads_nothing_puts_no_error_on_any_place(demo):
    from app.blueprint.map_panel import problem_places
    from utils.recipe_edit import SetValue
    demo.session.apply(SetValue(("analysis_groups", "g", "plots", "p", "from"), "no_such_place"))
    assert not demo.check_line().startswith("0 errors")
    assert not any(v["errors"] for v in problem_places(demo).values())    # the plot reads nothing that exists: the check says so on the plot, which has no place on the map


def test_the_tree_counts_errors_and_information_apart(demo):
    # D-1405: an advice is information (infos), not an error; an added bad step is an error
    node = {n.key: n for n in demo.tree()}["tier:schema:T:tier1"]
    assert node.problems == 0
    demo.add_step(demo.selection("tier:schema:T:tier1"), {"action": "polars_no_such_action"})
    node = {n.key: n for n in demo.tree()}["tier:schema:T:tier1"]
    assert node.problems == 1


def test_each_alerts_line_carries_the_key_of_the_place_that_fixes_it(demo):
    assert all(len(line) == 3 for line in demo.alert_lines())
    demo.add_step(demo.selection("tier:schema:T:tier1"), {"action": "polars_no_such_action"})
    lines = demo.alert_lines()
    errors = [line for line in lines if line[1] == "error"]
    assert len(errors) == 1 and errors[0][0].startswith("BLUEPRINT, error:")
    assert errors[0][2] == "tier:schema:T:tier1"
    assert demo.selection(errors[0][2]) is not None                                     # the screen can pick it
    assert all(key == "" or demo.selection(key) is not None for _, _, key in lines)      # a key is a place of the tree or nothing
    demo.undo()
    assert not [line for line in demo.alert_lines() if line[1] == "error"]


def test_an_alerts_line_about_a_step_carries_the_step(demo):
    """Item 660: the line of a problem of a step ends with the step, so that a click opens its form; another line keeps the key of its place."""
    key = next(n.key for n in demo.tree() if n.key.startswith("tier:") and demo.steps(demo.selection(n.key)))
    sel = demo.selection(key)
    node = SimpleNamespace(path=(*sel.steps_path, 0), element="step")
    assert demo.alert_key(node) == f"{key}{STEP_MARK}0"
    assert STEP_MARK not in demo.alert_key(SimpleNamespace(path=sel.steps_path[:-1], element="tier"))
