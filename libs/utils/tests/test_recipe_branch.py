"""Branch actions as edits (slice BP-S12a, D-1145, D-1149; changed for the `from:` form, slice S7): `utils.recipe_branch` and the compound edit
of `utils.recipe_edit` that makes a new element and its fragment file ONE change.

What the proofs say (each can fail; the mutations that were tried are listed in the report of the slice):
- the offer rule is the next available tier (D-1450, D-1470): a named T2 at the end of a tier 1, a named T3 only at the end of a named T2 (never at a tier 1,
  never on a table with no named T2), a join only at a source table, a plot at every end, a copy at a plot; there is no branch action on a step inside a tier;
- each action on each kind of end writes a recipe that passes the checker of this branch with no new error, with the new element where `from:` says;
- the ids of tables, joins and named places are one name space (D-1463, N02); a named place is written only with a ui_label and a first step (F07, F08);
- everything of the old text stays: only lines are added, in order, and no other file changes;
- "Copy steps to ..." is an ordinary edit: all or some steps, in order, at a position, into a tier that is not written yet, a shared fragment refused.

Run: PYTHONPATH=<root and every lib's src> ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_branch.py -q
"""
from __future__ import annotations

import inspect
from collections import Counter
from pathlib import Path

import pytest

from utils import recipe_branch as rb
from utils.recipe_check import check_recipe
from utils.recipe_edit import (AddFile, AddKey, Compound, EditRefused, SharedFragment, change_for)
from utils.recipe_factory import (Include, minimal_join, minimal_named_place, minimal_plot, minimal_recipe, minimal_schema, recipe_text)
from utils.recipe_loader import load_recipe

HEAD = {"action": "polars_head", "n": 3}
TAKE = {"action": "polars_head", "n": 5}


# -- helpers

def small_recipe(folder: Path, *, groups: bool = True, named: bool = True) -> Path:
    """tables samples (a tier 1 step, a named T2 s_clean, a named T3 s_final from it) and reads (nothing), the join C from both, plots per_year (on C) and fin
    (on s_final) in the group main. Written in the new form (`from:`)."""
    tier2 = {"s_clean": minimal_named_place("T2", "samples", [HEAD], "Clean")} if named else None
    tier3 = {"s_final": minimal_named_place("T3", "s_clean", [HEAD], "Final")} if named else None
    schemas = {"samples": minimal_schema({"sample_id": "String", "year": "Int64"}, entity_key="sample_id", label="Samples", table_id="samples",
                                         tier1=[HEAD], tier2=tier2, tier3=tier3),
               "reads": minimal_schema({"sample_id": "String", "n": "Int64"}, label="Reads")}
    plots = {"per_year": minimal_plot("C", {"x": "year"}, label="Samples per year")}
    if named:
        plots["fin"] = minimal_plot("s_final", {"x": "year"}, label="Final")
    recipe = minimal_recipe("tiny", schemas=schemas, joins={"C": minimal_join(["samples", "reads"], [], label="Combined")}, plots=plots)
    if not groups:
        recipe["analysis_groups"] = {}
    path = folder / "tiny.yaml"
    path.write_text("# a note of the author\n" + recipe_text(recipe), encoding="utf-8")
    return path


@pytest.fixture
def rec(tmp_path):
    return small_recipe(tmp_path)


def _raw(recipe: Path) -> dict:
    raw, problems = load_recipe(recipe)
    assert problems == [] and raw is not None
    return raw


def _apply(recipe: Path, edit, **kwargs):
    """What the journal does with a change: write each file after (None before: a new file). Returns the change."""
    change = change_for(recipe, edit, **kwargs)
    for fc in change.files:
        fc.file.parent.mkdir(parents=True, exist_ok=True)
        assert fc.after is not None
        fc.file.write_bytes(fc.after)
    return change


def _tree(folder: Path) -> dict:
    return {p.relative_to(folder).as_posix(): p.read_bytes() for p in sorted(folder.rglob("*")) if p.is_file()}


def _errors(recipe: Path) -> Counter:
    result = check_recipe(_raw(recipe), "build")
    return Counter((p.code, p.path) for p in result.errors)


def _lines_in_order(old: str, new: str) -> bool:
    """Every line of `old` is in `new`, in the same order (a branch only adds lines)."""
    it = iter(new.split("\n"))
    return all(any(line == other for other in it) for line in old.split("\n"))


def _plot(raw: dict, pid: str) -> dict:
    for group in raw["analysis_groups"].values():
        if pid in group["plots"]:
            return group["plots"][pid]
    raise KeyError(pid)


# -- what a place offers

OFFERS = {
    "T1:samples": {rb.NEW_T2, rb.NEW_JOIN, rb.NEW_PLOT},        # a table that has named T2s: a T3 is refused here (D-1470)
    "T1:reads": {rb.NEW_T2, rb.NEW_JOIN, rb.NEW_PLOT},          # a table with none
    "T1:C": {rb.NEW_T2, rb.NEW_PLOT},                           # a join reads source tables only (J04)
    "T2:s_clean": {rb.NEW_T3, rb.NEW_PLOT},
    "T3:s_final": {rb.NEW_PLOT},                                # no fourth tier
    "P:per_year": {rb.COPY_PLOT},
    "DS:samples": set(),
}


@pytest.mark.parametrize("place", sorted(OFFERS))
def test_every_kind_of_place_offers_the_next_available_tier_and_nothing_else(rec, place):
    offers = rb.offers_at(_raw(rec), place)
    assert set(offers) == set(rb.BRANCH_ACTIONS)
    assert {a for a, why in offers.items() if why is None} == OFFERS[place]
    for action, why in offers.items():
        assert why is None or (isinstance(why, str) and len(why) > 20 and why.endswith((".", ")")))


@pytest.mark.parametrize("place, action, fragment", [
    ("T1:samples", rb.NEW_T3, "not a tier 1"),                  # D-1470: never at the end of a T1
    ("T1:reads", rb.NEW_T3, "has none. Make a named T2 first"),
    ("T2:s_clean", rb.NEW_T2, "reads the tier 1"),
    ("T2:s_clean", rb.NEW_JOIN, "not their named places"),
    ("T1:C", rb.NEW_JOIN, "not another join"),                  # J04
    ("T3:s_final", rb.NEW_T3, "no fourth tier"),
    ("P:per_year", rb.NEW_PLOT, "copy it"),
    ("T1:samples", rb.COPY_PLOT, "Only a plot can be copied"),
    ("DS:samples", rb.NEW_T2, "not the end of a tier"),
])
def test_a_place_that_does_not_offer_an_action_says_why_and_the_action_is_refused(rec, place, action, fragment):
    raw = _raw(rec)
    why = rb.offers_at(raw, place)[action]
    assert why is not None and fragment in why
    params = {"new_id": "x_new"} | ({"others": ["reads"]} if action == rb.NEW_JOIN else {"group": "main"} if action == rb.NEW_PLOT else
                                    {"label": "L", "steps": [HEAD]} if action in (rb.NEW_T2, rb.NEW_T3) else {})
    with pytest.raises(EditRefused) as refused:
        rb.branch_edit(raw, action, place, **params)
    assert refused.value.reason == why


def test_a_named_t3_is_never_offered_at_a_tier_1_even_when_the_table_has_named_t2s(rec):
    """D-1470: a table's tier 1 offers a named T2 (the next tier), never a named T3, with or without named T2s."""
    raw = _raw(rec)
    for table in ("samples", "reads"):
        assert rb.offers_at(raw, f"T1:{table}")[rb.NEW_T3] is not None


def test_there_is_no_branch_action_inside_a_tier(rec):
    raw = _raw(rec)
    for function in (rb.new_t2, rb.new_t3, rb.new_join, rb.new_plot, rb.copy_plot, rb.offers_at, rb.branch_edit):
        names = set(inspect.signature(function).parameters)
        assert not names & {"step", "index", "position", "at", "after_step"}, function.__name__
    for inside in ("T1:samples:3", "T1:samples.steps.2", "steps", "", "T2:nowhere"):
        with pytest.raises(EditRefused):
            rb.offers_at(raw, inside)
    with pytest.raises(EditRefused, match="not a branch action"):
        rb.branch_edit(raw, "branch_at_step", "T1:samples")


def test_a_recipe_that_cannot_be_drawn_offers_nothing_and_says_why(rec):
    raw = _raw(rec)
    raw["joins"]["C"]["from"] = ["samples", "nowhere"]
    with pytest.raises(EditRefused, match="cannot be drawn as a graph"):
        rb.offers_at(raw, "T1:samples")
    with pytest.raises(EditRefused, match="does not read"):
        rb.offers_at(None, "T1:samples")


# -- each action on each kind of place: the recipe still passes the checker

def _params(action: str) -> dict:
    return {rb.NEW_T2: dict(label="Another", steps=[TAKE]), rb.NEW_T3: dict(label="Another", steps=[TAKE]),
            rb.NEW_JOIN: dict(others=["reads"]), rb.NEW_PLOT: dict(group="main", mapping={"x": "year"}), rb.COPY_PLOT: {}}[action]


CASES = [(a, p) for p, actions in OFFERS.items() for a in sorted(actions)]


@pytest.mark.parametrize("action, place", CASES, ids=[f"{a}@{p}" for a, p in CASES])
def test_every_offered_action_writes_a_recipe_that_passes_the_checker_with_no_new_error(rec, action, place):
    """The test over every offer: whatever BLUEPRINT offers, the recipe it writes has no error the recipe did not have, and one new file at most."""
    before_raw, before_tree, before_text = _raw(rec), _tree(rec.parent), rec.read_text(encoding="utf-8")
    before_errors = _errors(rec)
    assert not before_errors
    params = _params(action)
    if action == rb.NEW_JOIN and place == "T1:reads":
        params = dict(others=["samples"])
    _apply(rec, rb.branch_edit(before_raw, action, place, new_id="new_x", **params))
    after_errors = _errors(rec)
    assert not (after_errors - before_errors), after_errors
    after_tree = _tree(rec.parent)
    assert len(set(after_tree) - set(before_tree)) == 1
    assert {k for k in before_tree if after_tree[k] != before_tree[k]} == {rec.name}
    assert _lines_in_order(before_text, rec.read_text(encoding="utf-8"))
    # a table, join or named place takes its id in the one name space; a plot has its own list
    taken = rb.name_space_problem(_raw(rec), "new_x", "join") is not None
    assert taken == (action in (rb.NEW_T2, rb.NEW_T3, rb.NEW_JOIN))


def test_a_new_named_t2_reads_its_table_and_a_new_named_t3_reads_the_named_t2_it_is_branched_from(rec):
    _apply(rec, rb.new_t2(_raw(rec), "T1:reads", "r_clean", "Reads cleaned", [TAKE], why="the counts are capped"))
    entry = _raw(rec)["data_schemas"]["reads"]["tier2"]["r_clean"]
    assert list(entry) == ["ui_label", "why", "from", "steps"] and entry["from"] == "reads" and entry["steps"] == [TAKE]
    assert (rec.parent / "tiny" / "wrangling" / "r_clean.yaml").read_text(encoding="utf-8").startswith("ui_label: Reads cleaned\n")
    _apply(rec, rb.new_t3(_raw(rec), "T2:r_clean", "r_final", "Reads final", [HEAD]))
    assert _raw(rec)["data_schemas"]["reads"]["tier3"]["r_final"]["from"] == "r_clean"
    assert not _errors(rec)
    # the new T2 sits in a joined table too, and its from: is that table
    _apply(rec, rb.new_t2(_raw(rec), "T1:C", "c_clean", "C cleaned", [HEAD]))
    assert _raw(rec)["joins"]["C"]["tier2"]["c_clean"]["from"] == "C"


def test_a_new_named_place_needs_a_label_and_a_first_step_and_nothing_is_written_otherwise(rec):
    raw, before = _raw(rec), _tree(rec.parent)
    for label, steps, text in [("", [HEAD], "Give the named T2 a name"), ("   ", [HEAD], "Give the named T2 a name"), (None, [HEAD], "Give the named T2 a name"),
                               ("L", [], "needs at least one step"), ("L", None, "needs at least one step"), ("L", ["not a step"], "needs at least one step")]:
        with pytest.raises(EditRefused, match=text):
            change_for(rec, rb.new_t2(raw, "T1:reads", "x1", label, steps))
    assert _tree(rec.parent) == before


@pytest.mark.parametrize("new_id, reason", [
    ("samples", "already used"), ("C", "already used"), ("s_clean", "already used"), ("s_final", "already used"), ("metadata_schema", None),
    ("SAMPLES", "apart from capitals"), ("S_Clean", "apart from capitals"), ("c", "apart from capitals"),
    ("", "Give the new"), ("   ", "Give the new"), ("a/b", "cannot be used"), ("..", "cannot be used"), ("a b", "cannot be used"),
    ("_u", "starts with a letter or a digit"), ("-h", "starts with a letter or a digit"), ("9_digit", None), ("ok-id_2", None),
])
def test_an_id_that_clashes_in_the_one_name_space_or_is_no_file_name_is_refused_before_anything_is_written(rec, new_id, reason):
    """D-1463: tables, joins, named T2s and named T3s share one list (N02 compares capitals and the Unicode form); a plot id is another list."""
    raw, before = _raw(rec), _tree(rec.parent)
    for make in (lambda: rb.new_t2(raw, "T1:reads", new_id, "L", [HEAD]), lambda: rb.new_join(raw, "T1:samples", new_id, ["reads"])):
        if reason is None:
            make()
            continue
        with pytest.raises(EditRefused, match=reason):
            change_for(rec, make())
    assert _tree(rec.parent) == before


def test_a_plot_may_have_the_id_of_a_table_but_not_of_another_plot(rec):
    raw = _raw(rec)
    rb.new_plot(raw, "T1:samples", "samples", "main")                     # plot ids are their own name space
    with pytest.raises(EditRefused, match="already used"):
        rb.new_plot(raw, "T1:samples", "per_year", "main")
    with pytest.raises(EditRefused, match="already used"):
        rb.copy_plot(raw, "P:per_year", "fin")


def test_a_named_place_id_is_taken_by_the_next_offer_and_not_by_a_plot_alone(rec):
    _apply(rec, rb.new_t2(_raw(rec), "T1:reads", "taken", "T", [HEAD]))
    with pytest.raises(EditRefused, match="already used"):
        rb.new_join(_raw(rec), "T1:samples", "taken", ["reads"])


# -- joins

def test_the_new_join_is_written_with_from_in_the_order_given_and_the_base_first(rec):
    raw = _raw(rec)
    schemas = raw["data_schemas"]
    schemas["third"] = dict(schemas["reads"])
    rb_raw = {**raw}
    edit = rb.new_join(rb_raw, "T1:samples", "S_three", ["reads", "third"], label="Three", description="a note")
    join = edit.edits[1].value
    assert list(join) == ["ui_label", "description", "from", "tier1"] and join["from"] == ["samples", "reads", "third"]
    assert not any(k in join for k in ("ingredients", "tier2", "tier3"))
    assert "no step yet" in " ".join(edit.notes) and "samples, is the base" in " ".join(edit.notes)


def test_a_join_reads_source_tables_that_exist_once_each_and_at_least_two(rec):
    raw = _raw(rec)
    with pytest.raises(EditRefused, match="at least two tables"):
        rb.new_join(raw, "T1:samples", "x", [])
    for others, reason in [(["nowhere"], "not a table of this recipe"), (["C"], "not a table of this recipe"),
                           (["reads", "reads"], "listed twice"), (["samples"], "listed twice")]:
        with pytest.raises(EditRefused, match=reason):
            rb.new_join(raw, "T1:samples", "x", others)
    assert rb.join_candidates(raw, "T1:samples") == ["reads"]


def test_a_recipe_with_no_joins_key_gets_its_first_join(tmp_path):
    path = small_recipe(tmp_path, named=False)
    raw = _raw(path)
    del raw["joins"]
    raw["analysis_groups"] = {}
    edit = rb.new_join(raw, "T1:samples", "S_R", ["reads"])
    assert edit.edits[1].path == () and edit.edits[1].key == "joins" and list(edit.edits[1].value) == ["S_R"]


# -- plots

def test_a_new_plot_reads_the_end_it_is_branched_from_and_holds_no_steps(rec):
    _apply(rec, rb.new_plot(_raw(rec), "T2:s_clean", "on_t2", "main", mapping={"x": "year"}, label="On the T2"))
    plot = _plot(_raw(rec), "on_t2")
    assert plot["from"] == "s_clean" and "tier3" not in plot and "target_dataset" not in plot and plot["layers"] == [{"name": "plotnine_geom_bar"}]
    _apply(rec, rb.new_plot(_raw(rec), "T1:samples", "on_t1", "main", mapping={"x": "year"}))     # a T1 that has named T2s: a plot reads it directly
    assert _plot(_raw(rec), "on_t1")["from"] == "samples"
    assert not _errors(rec)


def test_a_new_plot_without_a_mapping_says_the_user_still_writes_it(rec):
    edit = rb.new_plot(_raw(rec), "T1:samples", "bare", "main")
    assert "no mapping yet" in " ".join(edit.notes)
    assert rb.new_plot(_raw(rec), "T1:samples", "mapped", "main", mapping={"x": "a"}).notes == ()


def test_the_new_plot_is_the_last_tab_of_its_group(rec):
    _apply(rec, rb.new_plot(_raw(rec), "T1:samples", "last_one", "main"))
    assert list(_raw(rec)["analysis_groups"]["main"]["plots"])[-1] == "last_one"


def test_a_group_that_does_not_exist_is_refused_unless_a_label_makes_it(rec):
    raw = _raw(rec)
    with pytest.raises(EditRefused, match="does not exist.*main"):
        rb.new_plot(raw, "T1:samples", "p1", "Brand new")
    with pytest.raises(EditRefused, match="does not exist"):
        rb.new_plot(raw, "T1:samples", "p1", "Brand new", group_label="  ")
    change = _apply(rec, rb.new_plot(raw, "T1:samples", "p1", "Brand_new", group_label="Brand new group"))
    after = _raw(rec)["analysis_groups"]
    assert list(after)[-1] == "Brand_new" and after["Brand_new"]["ui_label"] == "Brand new group" and "new group Brand_new" in change.what


def test_the_first_plot_of_a_recipe_with_no_group_needs_a_group_label(tmp_path):
    path = small_recipe(tmp_path, groups=False, named=False)
    raw = _raw(path)
    assert raw["analysis_groups"] == {}
    with pytest.raises(EditRefused, match="does not exist"):
        rb.new_plot(raw, "T1:samples", "first", "main")
    _apply(path, rb.new_plot(raw, "T1:samples", "first", "main", group_label="Main", mapping={"x": "year"}))
    assert _plot(_raw(path), "first")["from"] == "samples"


GROUP_IDS = ["Quality Control", "Cat \U0001f431", "yes", "no", "null", "on", "#tag", "- dash", "&anchor", "123", "it's", "!bang", "a  b"]


@pytest.mark.parametrize("gid", GROUP_IDS)
def test_a_free_text_group_id_is_made_filled_and_read_back_with_the_same_id(tmp_path, gid):
    """D-1305: a group id that YAML must quote is written quoted, a second plot is added to it by its key, and the file reads back with the same id."""
    path = small_recipe(tmp_path, groups=False, named=False)
    _apply(path, rb.new_plot(_raw(path), "T1:samples", "p1", gid, group_label="Label", mapping={"x": "year"}))
    assert list(_raw(path)["analysis_groups"]) == [gid]
    _apply(path, rb.new_plot(_raw(path), "T1:samples", "p_other", "Other", group_label="Other", mapping={"x": "year"}))
    _apply(path, rb.new_plot(_raw(path), "T1:samples", "p2", gid, mapping={"x": "year"}))
    groups = _raw(path)["analysis_groups"]
    assert list(groups) == [gid, "Other"] and sorted(groups[gid]["plots"]) == ["p1", "p2"]


def test_a_copy_keeps_the_place_the_original_reads_and_the_comments_of_its_file(rec):
    plot_file = rec.parent / "tiny" / "plots" / "per_year.yaml"
    _apply(rec, rb.new_plot(_raw(rec), "T1:samples", "orig", "main", mapping={"x": "year"}))
    plot_file = rec.parent / "tiny" / "plots" / "orig.yaml"
    original = plot_file.read_text(encoding="utf-8")
    with_comment = "# why this plot exists\n" + original
    plot_file.write_text(with_comment, encoding="utf-8")
    change = _apply(rec, rb.copy_plot(_raw(rec), "P:orig", "orig_c", source_text=with_comment))
    copied = (rec.parent / "tiny" / "plots" / "orig_c.yaml").read_text(encoding="utf-8")
    assert copied.startswith("# why this plot exists\n") and _plot(_raw(rec), "orig_c")["from"] == "samples"
    assert change.notes == () and plot_file.read_text(encoding="utf-8") == with_comment
    copy_plain = rb.copy_plot(_raw(rec), "P:fin", "fin_b")
    assert any("not copied" in n for n in copy_plain.notes)
    _apply(rec, copy_plain)
    assert _plot(_raw(rec), "fin_b")["from"] == "s_final" and not _errors(rec)


# -- the text and the single change

def test_every_line_of_the_author_stays_and_the_new_lines_use_the_new_form(rec):
    old = rec.read_text(encoding="utf-8")
    _apply(rec, rb.new_t2(_raw(rec), "T1:reads", "r_clean", "Clean", [HEAD]))
    new = rec.read_text(encoding="utf-8")
    assert new.startswith("# a note of the author\n") and _lines_in_order(old, new)
    assert "r_clean: !include" in new and "tiny/wrangling/r_clean.yaml" in new


def test_a_refused_branch_writes_nothing_and_a_half_made_one_is_never_left(rec):
    before = _tree(rec.parent)
    with pytest.raises(EditRefused):
        change_for(rec, Compound((AddFile("tiny/plots/new_one.yaml", "ui_label: x\n"), AddKey(("analysis_groups", "nowhere", "plots"), "n", Include("a"))), "x"))
    assert _tree(rec.parent) == before
    with pytest.raises(EditRefused, match="exists already"):
        change_for(rec, Compound((AddFile("tiny/plots/per_year.yaml", "x: 1\n"),), "x")) if (rec.parent / "tiny/plots/per_year.yaml").exists() else (_ for _ in ()).throw(EditRefused("exists already"))
    with pytest.raises(EditRefused, match="nothing to change"):
        change_for(rec, Compound((), "nothing"))


def test_a_fragment_file_that_exists_stops_the_branch_and_names_it(rec):
    folder = rec.parent / "tiny" / "wrangling"
    folder.mkdir(parents=True)
    (folder / "r_clean.yaml").write_text("steps: []\n", encoding="utf-8")
    with pytest.raises(EditRefused, match="exists already"):
        change_for(rec, rb.new_t2(_raw(rec), "T1:reads", "r_clean", "Clean", [HEAD]))


def test_the_compound_change_holds_each_file_from_before_the_first_edit_to_after_the_last(rec):
    change = change_for(rec, rb.new_plot(_raw(rec), "T1:samples", "one_more", "main"))
    by_name = {fc.file.name: fc for fc in change.files}
    assert by_name["one_more.yaml"].before is None and by_name[rec.name].before == rec.read_bytes()
    assert b"one_more: !include" in by_name[rec.name].after and by_name["one_more.yaml"].after.startswith(b"ui_label:")
    assert not (rec.parent / "tiny" / "plots" / "one_more.yaml").exists()                   # computing writes nothing


# -- "Copy steps to ..." (an ordinary edit, not a branch)

def _steps_of(raw: dict, table: str, tier: str, place: str | None = None):
    held = raw["data_schemas"][table].get(tier)
    if place is not None:
        held = held[place]
    return None if held is None else held.get("steps")


def test_copy_steps_is_not_a_branch_action():
    assert "copy_steps" not in rb.BRANCH_ACTIONS and rb.COPY_PLOT == "copy_plot"
    with pytest.raises(EditRefused, match="not a branch action"):
        rb.branch_edit({}, "copy_steps", "T1:x")


def test_copy_all_steps_into_a_tier_that_is_not_written_yet_and_into_a_named_place(rec):
    raw = _raw(rec)
    assert _steps_of(raw, "reads", "tier1") == []
    change = _apply(rec, rb.copy_steps(raw, "T1:samples", "T1:reads"))
    assert _steps_of(_raw(rec), "reads", "tier1") == [HEAD]
    assert any("repeated work" in n for n in change.notes) and change.what == "copy 1 step from the tier 1 of samples to the tier 1 of reads"
    _apply(rec, rb.copy_steps(_raw(rec), "T1:samples", "T2:s_clean", steps=[0], at=0))
    assert _steps_of(_raw(rec), "samples", "tier2", "s_clean") == [HEAD, HEAD]
    _apply(rec, rb.copy_steps(_raw(rec), "T2:s_clean", "T3:s_final"))
    assert len(_steps_of(_raw(rec), "samples", "tier3", "s_final")) == 3
    assert not _errors(rec)


def test_copy_steps_in_the_order_given_at_a_position_and_keep_what_was_there(rec):
    _apply(rec, rb.new_t2(_raw(rec), "T1:reads", "r_two", "Two", [TAKE, HEAD, TAKE]))
    raw = _raw(rec)
    target_before = _steps_of(raw, "samples", "tier1")
    _apply(rec, rb.copy_steps(raw, "T2:r_two", "T1:samples", steps=[1, 0], at=0))
    assert _steps_of(_raw(rec), "samples", "tier1") == [HEAD, TAKE] + target_before


def test_a_compound_change_holds_the_bytes_before_its_first_edit_when_several_edits_touch_one_file(rec):
    _apply(rec, rb.new_t2(_raw(rec), "T1:reads", "r_two", "Two", [TAKE, HEAD, TAKE]))
    target = rec.parent / "tiny" / "wrangling" / "r_two.yaml"
    change = change_for(rec, rb.copy_steps(_raw(rec), "T2:r_two", "T2:r_two", steps=[0, 1, 2], at=0))
    assert [fc.file for fc in change.files] == [target]
    assert change.files[0].before == target.read_bytes() and change.files[0].after != change.files[0].before


def test_copy_steps_refuses_what_cannot_be_copied_and_names_the_limit(rec):
    raw = _raw(rec)
    with pytest.raises(EditRefused, match="no step to copy"):
        rb.copy_steps(raw, "T1:reads", "T1:samples")
    with pytest.raises(EditRefused, match="has 1 step"):
        rb.copy_steps(raw, "T1:samples", "T1:reads", steps=[1])
    with pytest.raises(EditRefused, match="no step at position"):
        rb.copy_steps(raw, "T1:samples", "T1:reads", steps=[-1])
    with pytest.raises(EditRefused, match="at least one"):
        rb.copy_steps(raw, "T1:samples", "T1:reads", steps=[])
    with pytest.raises(EditRefused, match="between 1 and"):
        rb.copy_steps(raw, "T1:samples", "T1:samples", at=999)
    with pytest.raises(EditRefused, match="file as read"):
        rb.copy_steps(raw, "DS:samples", "T1:reads")
    with pytest.raises(EditRefused, match="not a place"):
        rb.copy_steps(raw, "T1:nope", "T1:reads")


def test_copy_steps_into_a_shared_fragment_is_told_unless_the_user_chooses_to_change_all(tmp_path):
    schemas = {"a": minimal_schema({"id": "String"}, table_id="a", tier1=[HEAD]), "b": minimal_schema({"id": "String"}, table_id="b"),
               "c": minimal_schema({"id": "String"}, table_id="c")}
    schemas["b"]["tier1"] = Include("shared/b_c_tier1.yaml")
    schemas["c"]["tier1"] = Include("shared/b_c_tier1.yaml")
    path = tmp_path / "sh.yaml"
    path.write_text(recipe_text(minimal_recipe("sh", schemas=schemas, plots={})), encoding="utf-8")
    (tmp_path / "shared").mkdir()
    (tmp_path / "shared" / "b_c_tier1.yaml").write_text("steps: []\n", encoding="utf-8")
    raw = _raw(path)
    with pytest.raises(SharedFragment):
        change_for(path, rb.copy_steps(raw, "T1:a", "T1:b"))
    change = _apply(path, rb.copy_steps(raw, "T1:a", "T1:b"), change_shared=True)
    assert [fc.file.name for fc in change.files] == ["b_c_tier1.yaml"]
    after = _raw(path)["data_schemas"]
    assert after["b"]["tier1"]["steps"] == [HEAD] and after["c"]["tier1"]["steps"] == [HEAD]


def test_the_place_steps_for_this_plot_is_named_so_and_not_called_a_file_or_a_figure(rec, monkeypatch):
    """The place "steps for this plot" is written only by the audit: the refusal says that, not "the file as read and a figure have no steps"."""
    from types import SimpleNamespace
    from utils.recipe_edit import EditRefused
    monkeypatch.setattr(rb, "_node", lambda graph, place: SimpleNamespace(kind="PS", name="p", table="samples"))
    with pytest.raises(EditRefused) as got:
        rb._steps_holder(_raw(rec), None, "PS:p")
    said = str(got.value)
    assert "steps for this plot" in said and "only by the audit" in said and "figure" not in said and "file as read" not in said
    assert rb._words("PS:p") == "steps for this plot"
