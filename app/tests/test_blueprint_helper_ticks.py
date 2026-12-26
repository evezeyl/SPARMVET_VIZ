"""The ticks of a proposal of the Claude helper, headless (D-1970): the changes to the recipe are taken together, every text on its own; only what is ticked is
applied, as one change, after the check of the recipe. No call to Claude: the proposals are written here.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_blueprint_helper_ticks.py -q
"""
from types import SimpleNamespace

import pytest
import yaml

from app.blueprint import used_panel
from app.blueprint.check_service import CheckService
from app.blueprint.helper_proposal import Proposal, ProposedEdit, Reviewed, apply_reviewed, review
from app.blueprint.helper_tab import check_after, refused_because, ticked_change
from app.blueprint.helper_ticks import chosen, label, left_over, split
from app.tests.test_blueprint_preview_service import CLEAN, M_DATA, T_DATA, quiet, write_source
from blueprint_arch.draft_session import DraftStore
from utils.recipe_edit import AddKey, InsertItem, RemoveItem, RemoveKey, SetValue

STEPS = ("joins", "C", "tier1", "steps")
NEW_STEP = {"action": "modif_filter", "column": "group", "op": "ne", "value": "C", "na": "keep"}


@pytest.fixture
def session(tmp_path):
    source = write_source(tmp_path / "source", CLEAN, t_data=T_DATA, m_data=M_DATA)
    held = quiet(DraftStore(tmp_path / "app" / "blueprint").import_recipe, source).session
    held.commit(held.change(AddKey(STEPS + (0,), "ui_label", "Metadata is added")))
    return held


def _proposal(*edits) -> Proposal:
    return Proposal("A change.", tuple(ProposedEdit(e, "because") for e in edits))


def _split(session, *edits):
    reviewed = review(session, _proposal(*edits))
    assert isinstance(reviewed, Reviewed), reviewed
    return split(session.recipe()[0], reviewed.proposal)


def _apply(session, parts, take, taken):
    report = CheckService(name_check=None, data_folders=session.data_folders).build_check(session.recipe_file)
    reviewed, why = refused_because(session, chosen(parts, take, taken), (report,), None)
    assert reviewed is not None, why
    apply_reviewed(session, reviewed)
    return session.recipe()[0]


def _steps(recipe):
    return recipe["joins"]["C"]["tier1"]["steps"]


def _mixed(session):
    """A step added, the sentence of the heading written, and the reason of the joined table."""
    return _split(session, InsertItem(STEPS, 2, NEW_STEP), AddKey(STEPS + (0,), "description", "Group C is left out."),
                  AddKey(("joins", "C"), "why", "To compare countries."))


def _numbers(parts):
    return {item.path[-1]: n for n, item in enumerate(parts.texts)}


def test_the_texts_are_told_apart_from_the_changes(session):
    parts = _mixed(session)
    assert parts.changes and sorted(_numbers(parts)) == ["description", "why"]
    assert [label(parts, t) for t in parts.texts if t.path[-1] == "description"] == ["C, tier1, step 1, sentence"]


def test_the_changes_without_any_text(session):
    parts = _mixed(session)
    after = _apply(session, parts, True, set())
    assert _steps(after)[2] == NEW_STEP
    assert "why" not in after["joins"]["C"] and "description" not in _steps(after)[0]


def test_one_text_of_two_with_the_changes(session):
    parts = _mixed(session)
    after = _apply(session, parts, True, {_numbers(parts)["why"]})
    assert after["joins"]["C"]["why"] == "To compare countries." and "description" not in _steps(after)[0] and len(_steps(after)) == 3


def test_a_text_without_the_changes(session):
    parts = _mixed(session)
    after = _apply(session, parts, False, {_numbers(parts)["why"]})
    assert after["joins"]["C"]["why"] == "To compare countries." and len(_steps(after)) == 2 and "description" not in _steps(after)[0]


def test_an_unticked_text_stays_as_it_was(session):
    parts = _split(session, SetValue(STEPS + (0, "ui_label"), "Countries are added"), RemoveItem(STEPS, 1))
    after = _apply(session, parts, True, set())
    assert _steps(after)[0]["ui_label"] == "Metadata is added" and len(_steps(after)) == 1


def test_a_removed_text_and_a_new_column_explanation_have_their_own_ticks(session):
    parts = _split(session, RemoveKey(STEPS + (0, "ui_label")), AddKey(STEPS + (0,), "column_descriptions", {"country": "Where.", "group": "Which."}),
                   InsertItem(STEPS, 2, NEW_STEP))
    assert len(parts.texts) == 3
    wanted = {n for n, t in enumerate(parts.texts) if t.path[-1] == "country"}
    step = _steps(_apply(session, parts, True, wanted))[0]
    assert step["ui_label"] == "Metadata is added" and step["column_descriptions"] == {"country": "Where."}


def test_one_undo_takes_all_of_it_back(session):
    before = session.recipe()[0]
    parts = _mixed(session)
    lines = len(session.changes())
    _apply(session, parts, True, {_numbers(parts)["why"]})
    assert len(session.changes()) == lines + 1
    session.undo()
    assert session.recipe()[0] == before


def test_nothing_ticked_is_nothing_to_apply(session):
    parts = _mixed(session)
    assert chosen(parts, False, set()).edits == ()


def test_a_ticked_part_the_recipe_check_refuses_is_named_and_not_written(session):
    plot = {"ui_label": "Another", "from": "C", "mapping": {"x": "group"}, "layers": [{"name": "plotnine_geom_bar", "params": {}}]}
    parts = _split(session, AddKey(("analysis_groups", "g", "plots"), "q", plot))
    assert [t.path[-1] for t in parts.texts] == ["ui_label"]
    before = session.recipe()[0]
    report = CheckService(name_check=None, data_folders=session.data_folders).build_check(session.recipe_file)
    reviewed, why = refused_because(session, chosen(parts, True, set()), (report,), None)
    assert reviewed is None and "[" in why and "ui_label" in why
    assert session.recipe()[0] == before


def test_the_panel_says_what_no_longer_agrees(session):
    parts = _split(session, AddKey(STEPS + (0,), "description", "Rows are sorted."), InsertItem(STEPS, 2, NEW_STEP))
    session.commit(session.change(AddKey(STEPS + (0,), "description", "Old sentence.")))
    parts = _split(session, SetValue(STEPS + (0, "description"), "Group C is left out."), InsertItem(STEPS, 2, NEW_STEP))
    assert left_over(parts, True, {0}) == {}
    assert list(left_over(parts, True, set()).values()) == ["Not taken: C, tier1, step 1, sentence. The old text stays and may still describe the recipe as it was before these changes."]
    assert list(left_over(parts, False, {0}).values()) == ["Check: C, tier1, step 1, sentence was written for the changed recipe and may not be true without the changes."]


def test_a_text_that_has_no_place_without_the_changes_is_named(session):
    parts = _split(session, InsertItem(STEPS, 2, {**NEW_STEP, "ui_label": "Group C is left out"}))
    assert list(left_over(parts, False, {0}).values()) == ["Left out: C, tier1, step 3, heading has no place without the changes to the recipe."]
    assert chosen(parts, False, {0}).edits == ()


def test_a_text_of_an_unchanged_element_gets_no_warning(session):
    parts = _split(session, AddKey(("metadata_schema",), "why", "To compare countries."), InsertItem(STEPS, 2, NEW_STEP))
    assert left_over(parts, False, {0}) == {} and left_over(parts, True, set()) == {}


def test_an_error_of_the_whole_proposal_does_not_stop_a_ticked_part(session):
    nameless = {"from": "C", "mapping": {"x": "group"}, "layers": [{"name": "plotnine_geom_bar", "params": {}}]}
    parts = _split(session, AddKey(("analysis_groups", "g", "plots"), "q", nameless), AddKey(("joins", "C"), "why", "To compare countries."))
    report = CheckService(name_check=None, data_folders=session.data_folders).build_check(session.recipe_file)
    full = check_after(session, review(session, parts.proposal).change, None)
    assert full.errors and not report.errors
    reviewed, why = refused_because(session, chosen(parts, True, set()), (report, full), None)
    assert reviewed is not None, why


@pytest.mark.parametrize("edit, warned", [
    (SetValue(STEPS + (1, "maintain_order"), False), False),
    (InsertItem(STEPS, 2, NEW_STEP), True),
    (SetValue(STEPS + (0, "how"), "inner"), True),
])
def test_the_reason_of_a_table_is_checked_only_when_its_steps_change(session, edit, warned):
    parts = _split(session, edit, AddKey(("joins", "C"), "why", "To compare countries."))
    assert bool(left_over(parts, False, {0})) is warned


@pytest.mark.parametrize("edit, warned", [
    (AddKey(("analysis_groups", "g", "plots", "p"), "theme", "plotnine_theme_bw"), False),
    (SetValue(("analysis_groups", "g", "plots", "p", "mapping", "x"), "country"), True),
    (SetValue(("analysis_groups", "g", "plots", "p", "layers", 0, "name"), "plotnine_geom_col"), True),
])
def test_the_name_of_a_plot_is_checked_only_when_what_it_shows_changes(session, edit, warned):
    parts = _split(session, edit, SetValue(("analysis_groups", "g", "plots", "p", "ui_label"), "Counts"))
    assert bool(left_over(parts, False, {0})) is warned


# -- an unticked text is not written at all: the bytes of the files --------------------------------------------------------------------------------------

def _rewrite(session, old, new):
    text = session.recipe_file.read_text()
    assert text.count(old) == 1, old
    session.recipe_file.write_text(text.replace(old, new))
    session.reread()


def _written(session, parts, take, taken):
    before = {p.relative_to(session.folder).as_posix(): p.read_text() for p in session.folder.rglob("*.yaml")}
    _apply(session, parts, take, taken)
    after = {p.relative_to(session.folder).as_posix(): p.read_text() for p in session.folder.rglob("*.yaml")}
    return before, after


@pytest.mark.parametrize("lines", [
    "info:\n  ui_label: Messy\n  description: 'A quoted one.'\n",
    'info:\n  ui_label: Messy\n  description: >-\n    A folded one,\n    on two lines.\n',
    "info:\n  ui_label: Messy\n  description: Plain.   # why it is so\n",
])
@pytest.mark.parametrize("edit", ["set", "whole block", "removed"])
def test_an_unticked_text_is_not_written_again(session, lines, edit):
    _rewrite(session, "info: {ui_label: Messy}\n", lines)
    path = ("info", "description")
    one = {"set": SetValue(path, "Another."), "removed": RemoveKey(path),
           "whole block": SetValue(("info",), {"ui_label": "Messy", "description": "Another."})}[edit]
    parts = _split(session, one, InsertItem(STEPS, 2, NEW_STEP))
    assert [t.slot for t in parts.texts] == [("description",)]
    before, after = _written(session, parts, True, set())
    main = session.recipe_file.relative_to(session.folder).as_posix()
    assert lines in after[main] and after[main] != before[main] and len(_steps(session.recipe()[0])) == 3


def test_an_unticked_text_in_a_shared_file_gives_no_copy(session):
    folder = session.recipe_folder
    plot = session.recipe()[0]["analysis_groups"]["g"]["plots"]["p"]
    text = session.recipe_file.read_text()
    start = text.index("      p:\n")
    session.recipe_file.write_text(text[:start] + "      p: !include plots/p.yaml\n      q: !include plots/p.yaml\n")
    (folder / "plots").mkdir(exist_ok=True)
    (folder / "plots" / "p.yaml").write_text("ui_label: 'P'   # shared\n" + yaml.safe_dump({k: v for k, v in plot.items() if k != "ui_label"}))
    session.reread()
    parts = _split(session, SetValue(("analysis_groups", "g", "plots", "p", "ui_label"), "Counts"), InsertItem(STEPS, 2, NEW_STEP))
    before, after = _written(session, parts, True, set())
    shared = (folder / "plots" / "p.yaml").relative_to(session.folder).as_posix()
    assert set(after) == set(before) and after[shared] == before[shared]


def test_an_unticked_heading_of_a_new_step_is_not_in_the_step(session):
    parts = _split(session, InsertItem(STEPS, 2, {**NEW_STEP, "ui_label": "Group C is left out"}), SetValue(STEPS + (0, "ui_label"), "New heading"))
    after = _apply(session, parts, True, set())
    assert _steps(after)[2] == NEW_STEP and _steps(after)[0]["ui_label"] == "Metadata is added"


# -- the texts of a figure -------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("name, params, key", [
    ("plotnine_labs", {"x": "Group"}, "x"), ("plotnine_labs", {"caption": "A caption."}, "caption"), ("plotnine_ggtitle", {"subtitle": "Under."}, "subtitle"),
    ("plotnine_xlab", {"label": "Group"}, "label"), ("plotnine_scale_fill_brewer", {"name": "Legend"}, "name"), ("plotnine_annotate", {"geom": "text", "label": "n=6"}, "label"),
    ("plotnine_geom_text", {"label": "all"}, "label"), ("plotnine_geom_label", {"label": "all"}, "label"),
])
def test_a_text_of_a_figure_has_its_own_tick(session, name, params, key):
    layers = ("analysis_groups", "g", "plots", "p", "layers")
    parts = _split(session, InsertItem(layers, 1, {"name": name, "params": params}))
    assert [t.slot for t in parts.texts] == [("params", key)] and parts.changes
    assert chosen(parts, True, set()).edits[0].edit.value["params"] == {k: v for k, v in params.items() if k != key}


def test_the_names_of_the_values_of_a_scale_have_their_own_ticks_beside_its_name(session):
    layers = ("analysis_groups", "g", "plots", "p", "layers")
    scale = {"name": "plotnine_scale_fill_manual", "params": {"name": "Legend", "labels": {"A": "Group A", "B": "Group B"}, "values": ["red", "blue"]}}
    parts = _split(session, InsertItem(layers, 1, scale))
    assert sorted(t.path[-1] for t in parts.texts) == ["A", "B", "name"]
    wanted = {n for n, t in enumerate(parts.texts) if t.path[-1] == "A"}
    assert chosen(parts, True, wanted).edits[0].edit.value["params"] == {"labels": {"A": "Group A"}, "values": ["red", "blue"]}


# -- the draft changed since the proposal ----------------------------------------------------------------------------------------------------------------

def test_ticks_of_a_proposal_are_not_applied_to_a_draft_that_changed_since(session):
    proposal = _proposal(InsertItem(STEPS, 2, NEW_STEP), AddKey(("joins", "C"), "why", "To compare countries."))
    whole = review(session, proposal)
    parts = split(session.recipe()[0], whole.proposal)
    report = CheckService(name_check=None, data_folders=session.data_folders).build_check(session.recipe_file)
    session.commit(session.change(RemoveItem(STEPS, 0)))
    reviewed, why, gone = ticked_change(session, parts, whole, report, True, set(), report, None)
    assert reviewed is None and gone and "changed since" in why


@pytest.mark.parametrize("word, shown", [("", False), ("cutoff", True)])
def test_the_list_of_old_texts_says_says_only_with_a_word(word, shown):
    html = str(used_panel.old_text_head(SimpleNamespace(where="step 2", word=word)))
    assert "step 2" in html and ("(says" in html) is shown
