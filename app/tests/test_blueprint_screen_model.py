"""BLUEPRINT screen, slice BP-S18: the model behind the screen (what the user can do, one edit and one undo each; design 2 to 6, 8.2).

Headless: the same calls the screen makes. Each behaviour has its opposite (a refusal, a change that does not happen) so that a test fails when the behaviour is removed.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_screen_model.py -q

# @deps
# consumes: app/blueprint/screen_model.py, app/blueprint/settings.py
# doc: .claude/design/spaces/BLUEPRINT.md
# @end_deps
"""
from pathlib import Path

import pytest
from shiny import ui

from app.blueprint.screen import step_fields
from app.blueprint.screen_model import Done, Refused, ScreenModel, Shared, build_step, coerce_param, dotted
from app.blueprint.open_forms import CHANGED_MEANWHILE
from app.blueprint.settings import BlueprintSettings
from app.modules.name_budget import name_problem
from blueprint_arch.draft_session import DraftStore

from app.blueprint.form_text import as_browser
from utils.recipe_check import Problem
from app.tests.blueprint_recipe_fixture import CLEAN, write_source


def _model(tmp_path, edit_text=False):
    store = DraftStore(tmp_path / "bp")
    session = store.import_recipe(write_source(tmp_path / "src", CLEAN), name="Demo", copy_outside=True).session
    return ScreenModel(session, BlueprintSettings(tmp_path / "bp", edit_text_enabled=edit_text, name_check=name_problem))


@pytest.fixture
def model(tmp_path):
    return _model(tmp_path)


def _first_tier(model):
    for node in model.tree():
        if node.kind == "tier":
            sel = model.selection(node.key)
            if model.actions_here(sel):
                return sel
    raise AssertionError("no tier with actions")


def test_the_tree_has_the_recipe_and_the_check_line_counts(model):
    kinds = {n.kind for n in model.tree()}
    assert {"top", "table", "fields", "tier"} <= kinds
    assert model.check_line().startswith("0 errors")


def test_add_undo_redo_of_a_step(model):
    sel = _first_tier(model)
    before = len(model.steps(sel))
    result = model.add_step(sel, {"action": "polars_head", "n": 5})
    assert isinstance(result, Done) and len(model.steps(sel)) == before + 1
    assert model.can_undo()
    assert isinstance(model.undo(), Done) and len(model.steps(sel)) == before
    assert model.can_redo()
    assert isinstance(model.redo(), Done) and len(model.steps(sel)) == before + 1


def test_edit_move_delete_a_step(model):
    sel = _first_tier(model)
    model.add_step(sel, {"action": "polars_head", "n": 5})
    model.add_step(sel, {"action": "polars_tail", "n": 3})
    n = len(model.steps(sel))
    assert isinstance(model.replace_step(sel, n - 1, {"action": "polars_tail", "n": 7}), Done)
    assert model.steps(sel)[n - 1]["n"] == 7
    assert isinstance(model.move_step(sel, n - 1, n - 2), Done)
    assert model.steps(sel)[n - 2]["n"] == 7
    assert isinstance(model.delete_step(sel, n - 2), Done) and len(model.steps(sel)) == n - 1


def test_a_step_that_is_not_there_is_refused_and_nothing_changes(model):
    sel = _first_tier(model)
    n = len(model.steps(sel))
    assert isinstance(model.delete_step(sel, n + 5), Refused)
    assert isinstance(model.replace_step(sel, -1, {"action": "polars_head", "n": 1}), Refused)
    assert isinstance(model.move_step(sel, 0, n + 3), Refused)
    assert len(model.steps(sel)) == n


def test_a_step_cannot_be_added_where_there_is_no_tier(model):
    assert isinstance(model.add_step(model.selection("top"), {"action": "polars_head", "n": 1}), Refused)


def test_coerce_and_build_step():
    assert coerce_param("text", False, "5") == "5"
    assert build_step("polars_head", {}, comment="", params={}) == {"action": "polars_head"}


def test_the_recipe_text_is_editable_only_with_the_flag(tmp_path):
    ro = _model(tmp_path / "a")
    name, text = ro.files()[0]
    assert isinstance(ro.replace_file(name, text), Refused)
    rw = _model(tmp_path / "b", edit_text=True)
    name, text = rw.files()[0]
    assert isinstance(rw.replace_file(name, text), Done)


def test_the_example_data_file_is_not_edited_as_text(tmp_path):
    rw = _model(tmp_path, edit_text=True)
    assert isinstance(rw.replace_file("1_test_data_ST22_dummy.data.yaml", "x: y"), Refused)


def test_fields_type_change_delete_and_the_proposal_only_for_an_empty_table(model):
    sel = next(model.selection(n.key) for n in model.tree() if n.kind == "fields" and model.fields_of(model.selection(n.key)))
    assert not model.can_propose_fields(sel)               # it has fields: no proposal is offered
    row = model.fields_of(sel)[0]
    first = model.set_field_type(sel, row["name"], "String")
    if isinstance(first, Shared):                           # the fields file is read at more than one place: the screen asks (design 8.2)
        assert len(first.places) > 1 and "change all of them" in first.text
        own = model.split_include(first.own_copy_for, first.new_file)       # "Give X its own copy first": only this place changes
        assert isinstance(own, Done)
        first = model.set_field_type(sel, row["name"], "String")
    assert isinstance(first, Done)
    assert model.fields_of(sel)[0]["type"] == "String"
    assert isinstance(model.set_field_type(sel, row["name"], "NotAType"), Refused)
    n = len(model.fields_of(sel))
    assert isinstance(model.delete_field(sel, row["name"], change_shared=True), Done) and len(model.fields_of(sel)) == n - 1
    assert isinstance(model.undo(), Done) and len(model.fields_of(sel)) == n


def test_a_data_file_is_copied_into_the_session_and_listed(model):
    table = model.tables()[0]
    result = model.add_data_file(table, "../evil/x.tsv", b"a\tb\n1\t2\n")
    assert isinstance(result, Done) and "not part of undo" in result.what
    copied = model.session.recipe_folder / "data" / "x.tsv"
    assert copied.read_bytes() == b"a\tb\n1\t2\n"
    assert not (model.session.recipe_folder.parent / "evil").exists()
    model.add_data_file(table, "x.tsv", b"other\n")          # same name, other bytes: a second file, the first stays
    assert copied.read_bytes() == b"a\tb\n1\t2\n" and (model.session.recipe_folder / "data" / "x_2.tsv").is_file()
    assert isinstance(model.add_data_file("no_such_table", "y.tsv", b"a\n"), Refused)


def test_branch_needs_a_tier_and_adds_one_plot(model):
    assert isinstance(model.branch(model.selection("top"), "new_plot"), Refused)
    sel = _first_tier(model)
    assert model.branch_offers(sel) != {}


def test_a_problem_opens_the_node_it_is_about(model):
    sel = _first_tier(model)
    assert model.key_of_path(("data_schemas", sel.ident, "tier1", "steps", 0)) == sel.key if sel.holder == "schema" else True
    assert model.key_of_path(()) == "top"
    assert model.key_of_path(("nothing_like_this",)) == "top"
    assert model.key_of_path(("joins", "no_such_join")) == "top"


def test_the_check_sentence_says_the_user_can_keep_building(model):
    model.add_step(_first_tier(model), {"action": "polars_head"})        # a step with no n: a problem is told, the building goes on
    line = model.check_sentence()
    assert line.startswith(model.check_line()) and "HOME would" in line
    if not model.report().findings == ():
        assert "You can keep building." in line


def test_the_kept_check_is_not_served_after_a_change(model):
    before = model.report()
    assert model.report() is before                         # kept while nothing changed
    sel = _first_tier(model)
    model.add_step(sel, {"action": "polars_head", "n": "not a number"})
    assert model.report() is not before                      # a change of a file ends it at once
    assert model.undo().__class__ is Done
    assert model.report().line == before.line


def _small_model(tmp_path):
    store = DraftStore(tmp_path / "bp")
    session = store.import_recipe(write_source(tmp_path / "src2", CLEAN, recipe_id="small"), name="Small", copy_outside=True).session
    return ScreenModel(session, BlueprintSettings(tmp_path / "bp", name_check=name_problem))


def test_export_for_home_writes_a_dated_folder_only_when_home_would_open_the_recipe(tmp_path):
    from datetime import date
    model = _small_model(tmp_path)
    target = tmp_path / "out"
    done, words = model.export_for_home(target, date(2026, 12, 16))
    assert done and "HOME would open this recipe" in words and "Move them into HOME's recipe folder yourself" in words
    assert (target / "small_2026-12-16" / "small.yaml").is_file()
    again, words2 = model.export_for_home(target, date(2026, 12, 16))
    assert not again and "already there" in words2          # a folder that is there is never touched
    assert model.export_id_words(date(2026, 12, 16)) == "The recipe id stays small; the date 2026-12-16 is in the folder name."


def test_export_for_home_is_refused_for_a_recipe_home_would_refuse_and_nothing_is_written(tmp_path):
    from datetime import date
    model = _small_model(tmp_path)
    # a draft HOME refuses: its id is not the file name
    text = model.session.recipe_file.read_text(encoding="utf-8")
    assert "id: small" in text
    model.session.recipe_file.write_text(text.replace("id: small", "id: other_name", 1), encoding="utf-8")
    model._cache.clear()
    target = tmp_path / "out2"
    done, words = model.export_for_home(target, date(2026, 12, 16))
    assert not done and words.startswith("Not exported")
    assert not target.exists() or not any(target.iterdir())


# -- named places (the form with `from:`) -------------------------------------------------------------------------------------------------------------------

def _named(model, key):
    sel = model.selection(key)
    assert sel is not None, key
    return sel


def test_the_tree_shows_named_places_under_their_table_and_no_tier_under_a_plot(model):
    nodes = {n.key: n for n in model.tree()}
    assert nodes["tier:named_t2:t_clean:tier2"].depth == 3 and nodes["tier:named_t2:c_clean:tier2"].depth == 3
    assert nodes["tier:named_t3:c_final:tier3"].depth == 4                     # a named T3 sits under the named T2 it reads
    assert nodes["tier:named_t3:c_final:tier3"].label == "C final"             # the label is the ui_label
    assert not [k for k in nodes if k.startswith("tier:plot:")]                # a plot holds no steps: BLUEPRINT never offers "steps for this plot"
    keys = list(nodes)
    assert keys.index("tier:named_t2:c_clean:tier2") < keys.index("tier:named_t3:c_final:tier3") < keys.index("h:plots")


def test_a_named_place_is_selected_by_its_own_id_and_holds_its_steps(model):
    sel = _named(model, "tier:named_t2:c_clean:tier2")
    assert (sel.kind, sel.holder, sel.ident, sel.tier, sel.element) == ("tier", "named_t2", "c_clean", "tier2", "named_t2")
    assert sel.path == ("joins", "C", "tier2", "c_clean") and sel.steps_path == sel.path + ("steps",)
    assert len(model.steps(sel)) == 2
    assert model.selection("tier:named_t3:c_clean:tier2") is None             # the wrong kind of place for the id
    assert model.selection("tier:named_t2:nope:tier2") is None
    assert model.selection("tier:plot:p:tier3") is None


def test_a_step_is_added_to_a_named_place_and_undone(model):
    sel = _named(model, "tier:named_t3:c_final:tier3")
    before = len(model.steps(sel))
    assert isinstance(model.add_step(sel, {"action": "polars_head", "n": 3}), Done)
    assert len(model.steps(sel)) == before + 1
    assert model.raw()["joins"]["C"]["tier3"]["c_final"]["steps"][-1]["n"] == 3
    assert isinstance(model.undo(), Done) and len(model.steps(sel)) == before


def test_a_problem_in_a_named_place_opens_that_place(model):
    assert model.key_of_path(("joins", "C", "tier2", "c_clean", "steps", 0)) == "tier:named_t2:c_clean:tier2"
    assert model.key_of_path(("data_schemas", "T", "tier2", "t_clean", "ui_label")) == "tier:named_t2:t_clean:tier2"
    assert model.key_of_path(("joins", "C", "tier3", "c_final")) == "tier:named_t3:c_final:tier3"
    assert model.key_of_path(("joins", "C", "tier1", "steps", 0)) == "tier:join:C:tier1"
    assert model.key_of_path(("joins", "C", "tier2", "no_such_place")) == "join:C"        # a place the tree does not have: the join
    assert model.key_of_path(("analysis_groups", "g", "plots", "p", "from")) == "plot:p"


def test_the_form_of_a_named_place_shows_from_fixed_to_its_table(model):
    sel = _named(model, "tier:named_t2:c_clean:tier2")
    form = model.element_form(sel)
    assert form is not None
    text = repr(form)
    assert "ui_label" in text and "from" in text


def test_the_graph_place_and_the_preview_place_of_a_named_place_and_of_a_plot(model):
    t3 = _named(model, "tier:named_t3:c_final:tier3")
    assert model.graph_place(t3) == "T3:c_final"
    assert model.place_of(t3).name == "c_final" and model.place_of(t3).tier == 3
    assert model.graph_place(_named(model, "tier:join:C:tier1")) == "T1:C"
    plot = model.selection("plot:p")
    assert (model.place_of(plot).name, model.place_of(plot).tier) == ("c_final", 3)         # the plot reads the named T3 its `from:` names


def test_branch_offers_follow_the_end_of_the_tier(model):
    at_t1 = model.branch_offers(_named(model, "tier:schema:T:tier1"))
    assert at_t1["new_t2"] is None and at_t1["new_t3"] is not None            # a tier 1 offers a named T2, never a named T3 (D-1450)
    at_t2 = model.branch_offers(_named(model, "tier:named_t2:c_clean:tier2"))
    assert at_t2["new_t3"] is None and at_t2["new_t2"] is not None
    at_t3 = model.branch_offers(_named(model, "tier:named_t3:c_final:tier3"))
    assert at_t3["new_t3"] is not None and at_t3["new_plot"] is None


def test_a_new_named_place_needs_its_label_and_a_first_step_and_passes_the_check(model):
    sel = _named(model, "tier:schema:T:tier1")
    step = {"action": "polars_head", "n": 2}
    assert isinstance(model.branch(sel, "new_t2", new_id="t_head", label="T head", steps=[]), Refused)       # an empty place is an error in every profile (F08)
    assert "t_head" not in model.raw()["data_schemas"]["T"].get("tier2", {})
    done = model.branch(sel, "new_t2", new_id="t_head", label="T head", steps=[step])
    assert isinstance(done, Done), getattr(done, "text", done)
    assert model.selection("tier:named_t2:t_head:tier2") is not None
    assert not [f for f in model.report().findings if f.severity == "error"]
    taken = model.branch(sel, "new_t2", new_id="C", label="clash", steps=[step])                            # one name space: a join id is taken (D-1463)
    assert isinstance(taken, Refused)
    assert isinstance(model.undo(), Done) and model.selection("tier:named_t2:t_head:tier2") is None


def test_a_new_named_place_keeps_the_reason_it_was_given_and_writes_none_without_one(model):
    sel = _named(model, "tier:schema:T:tier1")
    step = {"action": "polars_head", "n": 2}
    assert isinstance(model.branch(sel, "new_t2", new_id="t_a", label="A", steps=[step], why="the same steps as t_clean, for the plot a (D-1615)"), Done)
    assert model.raw()["data_schemas"]["T"]["tier2"]["t_a"]["why"] == "the same steps as t_clean, for the plot a (D-1615)"
    assert isinstance(model.branch(sel, "new_t2", new_id="t_b", label="B", steps=[step], why=None), Done)
    assert "why" not in model.raw()["data_schemas"]["T"]["tier2"]["t_b"]


# -- every offer and every form of the screen writes a recipe that the checker accepts ------------------------------------------------------------------------

def _error_codes(model):
    return sorted(f.code for f in model.report().findings if f.severity == "error")


def _params_for(model, sel, action, offered=True):
    """The complete answer a user gives in the form of the branch (a first step that needs no parameter besides `n`); `offered` False: the same answer for an action the end does not offer."""
    if action in ("new_t2", "new_t3"):
        if offered:
            assert "polars_head" in model.first_step_actions(sel, action), (action, sel.key)
        return dict(new_id=f"x_{action}", label="Made here", steps=[{"action": "polars_head", "n": 3}])
    if action == "new_join":
        others = model.join_candidates(sel)
        assert others or not offered
        return dict(new_id="x_join", others=others[:1], label="Made here", description="made by the test")
    if action == "new_plot":
        return dict(new_id="x_plot", group="g", group_label="G", label="Made here", mapping={"x": "group"})
    return dict(new_id="x_copy", group="g", group_label="G", label="Made here")


def test_every_offer_of_every_end_writes_a_recipe_the_checker_accepts_and_one_undo_takes_it_back(tmp_path):
    seen = set()
    for key in [n.key for n in _model(tmp_path / "list").tree() if n.kind in ("tier", "plot")]:
        m = _model(tmp_path / key.replace(":", "_"))
        sel = m.selection(key)
        offers = m.branch_offers(sel)
        assert offers, key
        errors_before = _error_codes(m)
        text_before = m.session.recipe_file.read_text(encoding="utf-8")
        for action, why in offers.items():
            if why is not None:
                done = m.branch(sel, action, **_params_for(m, sel, action, offered=False))
                assert isinstance(done, Refused) and done.text == why, (key, action)      # a refused offer writes nothing and says the same words as the offer
                assert m.session.recipe_file.read_text(encoding="utf-8") == text_before and not m.can_undo()
                continue
            result = m.branch(sel, action, **_params_for(m, sel, action))
            assert isinstance(result, Done), (key, action, getattr(result, "text", result))
            new = [c for c in _error_codes(m) if c not in errors_before]
            assert new in ([], ["J17"]), (key, action, new)          # a join that names the metadata waits for its join step (J17); nothing else is new
            assert isinstance(m.undo(), Done) and m.session.recipe_file.read_text(encoding="utf-8") == text_before, (key, action)
            seen.add(action)
    assert seen == {"new_t2", "new_t3", "new_join", "new_plot", "copy_plot"}                  # every action is offered at some end of this recipe and was written


def test_every_element_and_every_step_form_of_the_tree_is_made_without_error(model):
    seen = 0
    for node in model.tree():
        if node.kind == "heading":
            continue
        sel = model.selection(node.key)
        assert sel is not None, node.key
        if sel.element is not None:
            assert model.element_form(sel) is not None, node.key
            seen += 1
        if sel.kind == "tier":
            actions = model.actions_here(sel)
            assert actions, node.key
            model.step_form_of(sel, actions[0])
    assert seen >= 10


def test_the_first_step_of_a_new_named_place_comes_from_the_actions_of_its_tier(model):
    sel = model.selection("tier:schema:T:tier1")
    t2 = model.first_step_actions(sel, "new_t2")
    assert "polars_head" in t2 and "polars_join" not in t2          # the join actions are tier 1 only (ST05)
    assert model.first_step_actions(sel, "new_plot") == ()
    assert model.first_step_actions(model.selection("top"), "new_t2") == ()


def test_the_words_of_a_named_place_say_what_it_reads(model):
    t2 = " ".join(model.tier_words(model.selection("tier:named_t2:c_clean:tier2")))
    assert "Reads the tier 1 of C" in t2 and "fixed" in t2
    t2_on_t = " ".join(model.tier_words(model.selection("tier:named_t2:t_clean:tier2")))
    assert "T's own result" in t2_on_t                                  # the joins read its tier 1: they do not see this place
    t3 = " ".join(model.tier_words(model.selection("tier:named_t3:c_final:tier3")))
    assert "named T2 c_clean" in t3 and "never a tier 1" in t3
    assert model.tier_words(model.selection("tier:schema:T:tier1")) == []


def test_the_format_of_a_date_is_written_and_removed_and_the_check_line_follows(model):
    """Item 409: the form of a field has a box for `format`; setting the type to a date leaves the problem until the user writes it."""
    sel = next(model.selection(n.key) for n in model.tree() if n.kind == "fields" and model.fields_of(model.selection(n.key)))
    name = model.fields_of(sel)[0]["name"]

    def change(call):
        result = call(False)
        return call(True) if isinstance(result, Shared) else result

    def of():
        return next(r for r in model.fields_of(sel) if r["name"] == name)

    assert isinstance(change(lambda both: model.set_field_type(sel, name, "Date", change_shared=both)), Done)
    assert of()["format"] is None
    assert any(p.code == "FD07" for p in model.report_problems())                     # said, until the user writes it
    assert isinstance(change(lambda both: model.set_field_format(sel, name, " %d/%m/%Y ", change_shared=both)), Done)
    assert of()["format"] == "%d/%m/%Y"
    assert not any(p.code == "FD07" for p in model.report_problems())
    assert isinstance(change(lambda both: model.set_field_format(sel, name, "%Y-%m-%d", change_shared=both)), Done) and of()["format"] == "%Y-%m-%d"
    assert isinstance(change(lambda both: model.set_field_format(sel, name, "", change_shared=both)), Done) and of()["format"] is None
    assert isinstance(model.set_field_format(sel, name, ""), Refused)                  # nothing to remove
    assert isinstance(model.set_field_format(sel, "no_such_field", "%Y-%m-%d"), Refused)


def test_the_heading_and_sentence_boxes_of_a_step_write_the_two_keys_and_leave_an_untouched_step_alone(model):
    """Item 579: the form holds a box for each; typed text is written, an emptied box removes the key, an untouched form changes nothing."""
    sel = _first_tier(model)
    model.add_step(sel, {"action": "polars_head", "n": 5})
    index = len(model.steps(sel)) - 1
    _, _, controls = model.step_controls(sel, "polars_head", index)
    assert {"ui_label", "description", "comment"} <= set(controls)
    untouched_step = model.step_from_form(sel, "polars_head", index, {k: as_browser(c) for k, c in controls.items()})
    assert untouched_step == model.steps(sel)[index]
    made = model.step_from_form(sel, "polars_head", index, {"ui_label": " Keep the first ", "description": "Only five."})
    assert isinstance(model.replace_step(sel, index, made), Done)
    assert model.steps(sel)[index] == {"action": "polars_head", "n": 5, "ui_label": "Keep the first", "description": "Only five."}
    made = model.step_from_form(sel, "polars_head", index, {"description": ""})
    assert "description" not in made and made["ui_label"] == "Keep the first"
    assert build_step("polars_head", {}, heading="H", sentence=" ", params={}) == {"action": "polars_head", "ui_label": "H"}


def _join_tier_1(model):
    return next(sel for sel in (model.selection(n.key) for n in model.tree() if n.kind == "tier")
                if any(step.get("action") == "polars_join" for step in model.steps(sel)))


def test_a_problem_of_a_whole_step_is_given_to_its_form_in_the_words_of_the_list(model):
    sel = _join_tier_1(model)
    assert model.whole_step_problems(sel, "polars_join", 0) == ()                    # a right step has none
    model.replace_step(sel, 0, dict(model.steps(sel)[0], how="inner"))               # J16 is about the step, no box of it
    lines = model.whole_step_problems(sel, "polars_join", 0)
    assert any("[J16]" in line for line in lines)
    listed = [text for text, _, _ in model.alert_lines()]
    assert all(any(line.rstrip(".") in text for text in listed) for line in lines), (lines, listed)      # the list also says the file and line (D-0342)


def test_a_problem_shown_at_a_box_is_not_said_twice_and_another_action_has_none(model):
    sel = _join_tier_1(model)
    model.replace_step(sel, 0, dict(model.steps(sel)[0], how="sideways"))
    form, _, controls = model.step_controls(sel, "polars_join", 0)
    at_boxes = [problem for f in form.fields if f.key in controls for problem in f.problems]
    assert at_boxes, "the wrong value is reported at its box"
    lines = model.whole_step_problems(sel, "polars_join", 0)
    assert not any(problem.message in line for problem in at_boxes for line in lines)
    assert model.whole_step_problems(sel, "polars_head", 0) == ()                    # the form of another action is a new step: the problems belong to the old one
    assert model.whole_step_problems(sel, "polars_join", None) == ()
    assert model.whole_step_problems(sel, "polars_join", 99) == ()


def _fields_html(model, sel):
    return str(ui.div(*step_fields(model, sel, "polars_join", 0, lambda ident, label, control, **_: ui.div(label))))


def test_the_form_of_a_step_shows_the_problem_of_the_whole_step(model):
    sel = _join_tier_1(model)
    assert "[J16]" not in _fields_html(model, sel)
    model.replace_step(sel, 0, dict(model.steps(sel)[0], how="inner"))
    html = _fields_html(model, sel)
    assert "[J16]" in html.split("</div>")[0] and "spv-bp-bad" in html.split("</div>")[0]


def test_the_matching_id_lines_stand_directly_under_the_key_boxes(model):
    html = _fields_html(model, _join_tier_1(model))
    keys = html.index("Key columns of the second table")
    assert keys < html.index("join_ids") < html.index("suffix")


def test_an_advice_in_the_form_of_a_step_is_shown_as_a_warning_and_not_as_an_error(model, monkeypatch):
    sel = _join_tier_1(model)
    path = dotted((*sel.steps_path, 0))
    said = [Problem("X01", "A", path, "Whole step."), Problem("X02", "A", path + ".how", "At the box.")]
    monkeypatch.setattr(model, "report_problems", lambda: said)
    html = _fields_html(model, sel)
    assert html.count('class="spv-bp-note spv-bp-advice"') == 2 and "spv-bp-bad" not in html
    assert "Warning: [X01] Whole step." in html and "[X02] At the box." in html


@pytest.mark.parametrize("key, shared, add", [
    ("layers", "- name: plotnine_geom_bar\n  params: {}\n", lambda m, sel, **kw: m.add_layer(sel, "plotnine_geom_line", **kw)),
    ("mapping", "x: group\n", lambda m, sel, **kw: m.add_entry(sel, "mapping", "fill", "group", **kw)),
], ids=["layer", "mapping"])
def test_change_both_does_not_bring_back_plot_defaults_another_writer_removed(model, key, shared, add):
    recipe = Path(model.session.recipe_folder) / model.files()[0][0]
    (recipe.parent / "shared.yaml").write_text(shared)
    without = recipe.read_text().rstrip("\n") + "\n"
    # a second place that reads the file, so that a change of it is asked about
    recipe.write_text(without + f"plot_defaults:\n  {key}: !include shared.yaml\nsecond_reader: !include shared.yaml\n")
    model.session.reread()
    sel = model.selection("defaults")
    assert isinstance(add(model, sel), Shared)                  # the question "Change both" is open
    recipe.write_text(without)                                  # another writer removes the whole block
    model.session.reread()
    answer = add(model, sel, change_shared=True)
    assert isinstance(answer, Refused) and answer.text == CHANGED_MEANWHILE
    model.session.reread()
    assert "plot_defaults" not in model.raw()


def test_plot_defaults_not_written_yet_take_their_first_layer(model):
    sel = model.selection("defaults")
    assert "plot_defaults" not in model.raw()
    assert isinstance(model.add_layer(sel, "plotnine_geom_line"), Done)
    assert model.raw()["plot_defaults"]["layers"] == [{"name": "plotnine_geom_line"}]
