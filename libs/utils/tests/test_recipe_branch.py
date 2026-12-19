"""Branch actions as edits (slice BP-S12a, D-1145, D-1149; design of BLUEPRINT round 2, section 3): `utils.recipe_branch` and the compound edit
of `utils.recipe_edit` that makes a new element and its fragment file ONE change.

What the proofs say (each can fail; the mutations that were tried are listed in the report of the slice):
- every kind of tier end offers what the format holds, and says why for what it does not (a join reads tables and the tier 1 of them, a plot reads
  a table after its tier 2, a plot is copied); there is no branch action on a step inside a tier;
- each action on each kind of tier end gives a recipe in which the map (the lineage) has exactly one more child at that node, the recipe check is
  unchanged apart from the new element, and the new fragment file is where the shipped recipes put it;
- everything of the old text stays: only lines are added, in order, and no other file changes;
- edge cases: an id in use, an id that is no file name, an unknown or repeated ingredient, a group that does not exist, a recipe with no `joins`,
  an empty `joins`, a recipe that cannot be drawn, nothing written when an edit is refused;
- "Copy steps to ..." is an ordinary edit: all or some steps, in order, at a position, into a tier that is not written yet, a shared fragment refused.

Run: PYTHONPATH=<root and every lib's src> ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_branch.py -q
"""
from __future__ import annotations

import inspect
import shutil
from collections import Counter
from pathlib import Path

import pytest

from utils import recipe_branch as rb
from utils.lineage_data import lineage_of
from utils.recipe_check import check_recipe
from utils.recipe_edit import (AddFile, AddKey, Compound, EditRefused, SharedFragment, SetValue, change_for, include_places)
from utils.recipe_factory import Include, minimal_join, minimal_plot, minimal_recipe, minimal_schema, recipe_text
from utils.recipe_loader import load_recipe

ROOT = Path(__file__).resolve().parents[3]
DEMO = "1_test_data_ST22_dummy"


# -- helpers

@pytest.fixture
def demo(tmp_path):
    """A private copy of the demo recipe with its fragments (the recipe that Eve's example of D-1149 is in)."""
    shutil.copy(ROOT / "testing" / "recipes" / f"{DEMO}.yaml", tmp_path)
    shutil.copytree(ROOT / "testing" / "recipes" / DEMO, tmp_path / DEMO)
    return tmp_path / f"{DEMO}.yaml"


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


def _children(raw: dict) -> dict:
    lineage = lineage_of(raw)
    found: dict = {n.id: [] for n in lineage.nodes}
    for parent, child in lineage.edges:
        found[parent].append(child)
    return found


def _problems(recipe: Path) -> Counter:
    result = check_recipe(_raw(recipe), "build")
    return Counter((p.code, p.severity, p.path) for p in result.problems)


def _lines_in_order(old: str, new: str) -> bool:
    """Every line of `old` is in `new`, in the same order (a branch only adds lines)."""
    it = iter(new.split("\n"))
    return all(any(line == other for other in it) for line in old.split("\n"))


HEAD = {"action": "polars_head", "n": 3}


def small_recipe(folder: Path, *, joins=True, groups=True) -> Path:
    """A small recipe written inline: tables samples (one step in its tier 1) and reads, a join C, a plot on C in the group main."""
    schemas = {"samples": minimal_schema({"sample_id": "String", "year": "Int64"}, entity_key="sample_id", label="Samples", table_id="samples", tier1=[HEAD]),
               "reads": minimal_schema({"sample_id": "String", "n": "Int64"}, label="Reads")}
    plots = {"per_year": minimal_plot("C", {"x": "year"}, label="Samples per year")}
    recipe = minimal_recipe("tiny", schemas=schemas, joins={"C": minimal_join(["samples", "reads"], [], label="Combined")}, plots=plots)
    if not joins:
        del recipe["joins"]
        recipe["analysis_groups"] = {}
    if not groups:
        recipe["analysis_groups"] = {}
    path = folder / "tiny.yaml"
    path.write_text("# a note of the author\n" + recipe_text(recipe), encoding="utf-8")
    return path


# -- what a place offers

def test_every_node_of_the_demo_map_offers_what_the_format_holds(demo):
    """Each kind of end, read from the whole demo recipe: a table's tier 1 offers a join and (without a tier 2 step) a plot; a tier 2 end offers a
    plot; a join offers a plot; a plot offers a copy; nothing else is offered and each refusal has its sentence."""
    raw = _raw(demo)
    graph_kinds = {}
    for node in lineage_of(raw).nodes:
        offers = rb.offers_at(raw, node.id)
        assert set(offers) == set(rb.BRANCH_ACTIONS)
        for action, why in offers.items():
            assert why is None or (isinstance(why, str) and len(why) > 20 and why.endswith((".", ")")))
        kind = node.kind if node.kind != "result" else "T1"
        graph_kinds.setdefault((kind, node.table_kind), set()).add(tuple(a for a, w in offers.items() if w is None))
    assert graph_kinds[("T3", "plot")] == {(rb.COPY_PLOT,)}
    assert graph_kinds[("T2", "original")] == {(rb.NEW_PLOT,)} and graph_kinds[("T2", "joined")] == {(rb.NEW_PLOT,)}
    assert (rb.NEW_JOIN, rb.NEW_PLOT) in graph_kinds[("T1", "original")] and (rb.NEW_JOIN,) in graph_kinds[("T1", "original")]
    assert graph_kinds[("T1", "joined")] <= {(rb.NEW_PLOT,), ()}


@pytest.mark.parametrize("place, action, fragment", [
    ("T1:ResFinder", rb.NEW_PLOT, "tier 2 (1 step): branch from the tier 2 end"),      # the table has a tier 2: a plot reads after it
    ("T2:ResFinder", rb.NEW_JOIN, "not their tier 2"),                                   # a join reads tier 1
    ("T1:FastP_with_metadata", rb.NEW_JOIN, "not another join"),                         # J04
    ("T3:miaou", rb.NEW_JOIN, "Nothing reads a plot"),
    ("T3:miaou", rb.NEW_PLOT, "copy it"),
    ("T1:FastP", rb.COPY_PLOT, "Only a plot can be copied"),
    ("DS:FastP", rb.NEW_JOIN, "not the end of a tier"),
    ("T1:metadata_schema", rb.NEW_JOIN, "metadata table is not a place"),
    ("T2:metadata_schema", rb.NEW_PLOT, "metadata table is not a place"),
])
def test_a_place_that_does_not_offer_an_action_says_why_and_the_action_is_refused(demo, place, action, fragment):
    raw = _raw(demo)
    why = rb.offers_at(raw, place)[action]
    assert why is not None
    if "tier 2 (1 step)" in fragment:
        assert "tier 2" in why and "branch from the tier 2 end" in why
    else:
        assert fragment in why
    params = {"new_id": "x_new"} | ({"others": []} if action == rb.NEW_JOIN else {"group": "g"} if action == rb.NEW_PLOT else {})
    with pytest.raises(EditRefused) as refused:
        rb.branch_edit(raw, action, place, **params)
    assert refused.value.reason == why


def test_an_empty_tier_2_is_the_end_of_the_tier_1(demo):
    """A tier 2 with no step is the table of its tier 1 (identity): the place of it is that tier 1 and offers what the tier 1 offers."""
    raw = _raw(demo)
    assert raw["data_schemas"]["FastP"].get("tier2") is None
    assert rb.end_of(raw, "T2:FastP") == "T1:FastP" and rb.end_of(raw, "T2:ResFinder") == "T2:ResFinder"
    assert rb.offers_at(raw, "T2:FastP") == rb.offers_at(raw, "T1:FastP")
    edit = rb.new_join(raw, "T2:FastP", "from_empty_tier2", ["Quast"])
    assert "branch from the tier 1 of table FastP" in edit.what


def test_there_is_no_branch_action_inside_a_tier(demo):
    """Branching is at the end of a tier (D-1149): no action takes a step, an index or a position, and the id of a step is not a place."""
    raw = _raw(demo)
    for function in (rb.new_join, rb.new_plot, rb.copy_plot, rb.offers_at, rb.branch_edit):
        names = set(inspect.signature(function).parameters)
        assert not names & {"step", "steps", "index", "position", "at", "after_step"}, function.__name__
    for inside in ("T1:FastP:3", "T1:FastP.steps.2", "T1:FastP/steps/0", "steps", ""):
        with pytest.raises(EditRefused, match="not a place"):
            rb.offers_at(raw, inside)
    with pytest.raises(EditRefused, match="not a branch action"):
        rb.branch_edit(raw, "branch_at_step", "T1:FastP")


def test_a_recipe_that_cannot_be_drawn_offers_nothing_and_says_why(tmp_path):
    path = small_recipe(tmp_path)
    raw = _raw(path)
    raw["joins"]["C"]["ingredients"].append({"dataset_id": "nowhere"})
    with pytest.raises(EditRefused, match="cannot be drawn as a graph"):
        rb.offers_at(raw, "T1:samples")
    with pytest.raises(EditRefused, match="does not read"):
        rb.offers_at(None, "T1:samples")


# -- each action on each kind of tier end

CASES = [
    # (action, place, params, parent of the new node in the map, the new node)
    (rb.NEW_JOIN, "T1:FastP", dict(new_id="FastP_Quast", others=["Quast", "metadata_schema"]), "T1:FastP", "T1:FastP_Quast"),
    (rb.NEW_JOIN, "T1:ResFinder", dict(new_id="ResFinder_alone", others=[]), "T1:ResFinder", "T1:ResFinder_alone"),       # the table has a tier 2
    (rb.NEW_JOIN, "T2:FastP", dict(new_id="from_empty_t2", others=["Bracken"]), "T1:FastP", "T1:from_empty_t2"),
    (rb.NEW_PLOT, "T1:FastP", dict(new_id="fastp_new", group="Quality Control", mapping={"x": "sample_id"}), "T1:FastP", "T3:fastp_new"),
    (rb.NEW_PLOT, "T1:Quast_with_metadata", dict(new_id="quast_new", group="AMR_Insight"), "T1:Quast_with_metadata", "T3:quast_new"),
    (rb.NEW_PLOT, "T2:ResFinder", dict(new_id="res_new", group="AMR_Insight", label="A new look"), "T2:ResFinder", "T3:res_new"),
    (rb.NEW_PLOT, "T2:MLST_with_metadata", dict(new_id="mlst_new", group="Quality Control"), "T2:MLST_with_metadata", "T3:mlst_new"),
    (rb.NEW_PLOT, "T2:FastP", dict(new_id="from_empty_t2_plot", group="Quality Control"), "T1:FastP", "T3:from_empty_t2_plot"),
    (rb.COPY_PLOT, "T3:miaou", dict(new_id="miaou_b"), "T1:Quast_with_metadata", "T3:miaou_b"),
    (rb.COPY_PLOT, "T3:amr_heatmap", dict(new_id="amr_b", group="Quality Control", label="AMR again"), "T2:ResFinder", "T3:amr_b"),
]


@pytest.mark.parametrize("action, place, params, parent, new_node", CASES, ids=[f"{c[0]}@{c[1]}" for c in CASES])
def test_each_action_on_each_kind_of_end_adds_one_child_at_that_node_and_nothing_else(demo, action, place, params, parent, new_node):
    before_raw = _raw(demo)
    before_tree, before_text = _tree(demo.parent), demo.read_text(encoding="utf-8")
    before_children, before_problems = _children(before_raw), _problems(demo)
    change = _apply(demo, rb.branch_edit(before_raw, action, place, **params))
    after_raw = _raw(demo)
    after_children = _children(after_raw)

    # the map: one more child at that node, the old children kept (the order is the map's), every other node unchanged; a new join is also a child
    # of each other table it reads
    parents = [a for a, b in lineage_of(after_raw).edges if b == new_node]
    assert parent in parents
    expected_parents = {parent} | ({f"T1:{t}" for t in params["others"] if t != "metadata_schema"} if action == rb.NEW_JOIN else set())
    assert set(parents) == expected_parents
    assert sorted(after_children[parent]) == sorted(before_children[parent] + [new_node])
    assert {k: sorted(v) for k, v in after_children.items() if k not in expected_parents | {new_node}} == \
           {k: sorted(v) for k, v in before_children.items() if k not in expected_parents}
    assert all(sorted(after_children[k]) == sorted(before_children[k] + [new_node]) for k in expected_parents)
    if action == rb.NEW_JOIN:
        assert lineage_of(after_raw).node(new_node).kind in ("T1", "result")
        assert after_raw["joins"][params["new_id"]]["ingredients"][0] == {"dataset_id": place.split(":")[1]}
    if action == rb.COPY_PLOT:
        # the copy reads the same table; only the label (and the group, when named) differs
        src, new = _plot(after_raw, place.split(":")[1]), _plot(after_raw, params["new_id"])
        assert {k: v for k, v in new.items() if k != "ui_label"} == {k: v for k, v in src.items() if k != "ui_label"}
        assert new["ui_label"] == params.get("label", f"{src['ui_label']} (copy)")

    # the check is unchanged apart from the new element: nothing before is gone, nothing new elsewhere
    after_problems = _problems(demo)
    assert not before_problems - after_problems
    new_path = {"joins": f"joins.{params.get('new_id')}", "plot": f"analysis_groups.{params.get('group')}.plots.{params.get('new_id')}"}
    for (code, severity, path), n in (after_problems - before_problems).items():
        assert path.startswith((new_path["joins"], "analysis_groups")) and params["new_id"] in path, (code, path)

    # files: the recipe only gained lines (in order), the new fragment is where the shipped recipes put its kind, nothing else changed
    after_tree = _tree(demo.parent)
    new_files = sorted(set(after_tree) - set(before_tree))
    assert len(new_files) == 1
    folder, name = (("assembly", f"{params['new_id']}_assembly.yaml") if action == rb.NEW_JOIN else ("plots", f"{params['new_id']}.yaml"))
    assert new_files[0] == f"{DEMO}/{folder}/{name}"
    assert any(f.startswith(f"{DEMO}/{folder}/") for f in before_tree), "the shipped recipe keeps this kind of file in this folder"
    assert {k for k in before_tree if after_tree[k] != before_tree[k]} == {demo.name}
    assert _lines_in_order(before_text, demo.read_text(encoding="utf-8"))
    assert sorted(f.file.name for f in change.files) == sorted([demo.name, name])


def _plot(raw: dict, pid: str) -> dict:
    for group in raw["analysis_groups"].values():
        if pid in group["plots"]:
            return group["plots"][pid]
    raise KeyError(pid)


def test_the_new_join_reads_its_tables_in_the_order_given_and_the_base_first(demo):
    raw = _raw(demo)
    _apply(demo, rb.new_join(raw, "T1:Quast", "Quast_three", ["Bracken", "FastP"], label="Three", description="a note"))
    join = _raw(demo)["joins"]["Quast_three"]
    assert [i["dataset_id"] for i in join["ingredients"]] == ["Quast", "Bracken", "FastP"]
    assert list(join) == ["ui_label", "description", "ingredients", "tier1"] and join["ui_label"] == "Three" and join["tier1"] == {"steps": []}
    assert (demo.parent / DEMO / "assembly" / "Quast_three_assembly.yaml").read_text() == "steps: []\n"


def test_a_new_plot_is_a_bar_chart_with_no_aesthetic_until_it_is_given_and_the_check_speaks_of_the_new_plot_only(demo):
    """Without `mapping` the entry has an empty one: the app does not choose an aesthetic for the user. What the check says about it is the
    check's (today only the advice that it has no description: an empty mapping is not reported, see the report of the slice)."""
    before = _problems(demo)
    _apply(demo, rb.new_plot(_raw(demo), "T1:FastP", "bare", "Quality Control"))
    plot = _plot(_raw(demo), "bare")
    assert plot == {"ui_label": "Plot of FastP", "target_dataset": "FastP", "mapping": {}, "layers": [{"name": "plotnine_geom_bar"}]}
    new = _problems(demo) - before
    assert new and all(path.startswith("analysis_groups.Quality Control.plots.bare") for (_, _, path) in new)


def test_the_new_plot_is_the_last_tab_of_its_group(demo):
    raw = _raw(demo)
    _apply(demo, rb.new_plot(raw, "T1:FastP", "last_one", "Quality Control"))
    assert list(_raw(demo)["analysis_groups"]["Quality Control"]["plots"])[-1] == "last_one"


# -- the text: the author's lines stay, and a copy keeps the comments of the file it copies

def test_every_line_of_the_author_stays_and_the_new_lines_use_the_shipped_form(tmp_path):
    path = small_recipe(tmp_path)
    old = path.read_text(encoding="utf-8")
    _apply(path, rb.new_join(_raw(path), "T1:samples", "S_R", ["reads"]))
    new = path.read_text(encoding="utf-8")
    assert new.startswith("# a note of the author\n") and _lines_in_order(old, new)
    assert "  S_R:\n    ui_label: samples + reads\n    ingredients:\n    - dataset_id: samples\n    - dataset_id: reads\n    tier1: !include 'tiny/assembly/S_R_assembly.yaml'" in new


def test_a_copy_of_a_plot_keeps_the_comments_of_its_file_and_changes_only_the_label_line(demo):
    plot_file = demo.parent / DEMO / "plots" / "miaou.yaml"
    original = plot_file.read_text(encoding="utf-8")
    with_comment = "# why this plot exists: a comment of the author\n" + original.replace("layers:\n", "layers:  # the geom, then the facets\n", 1)
    plot_file.write_text(with_comment, encoding="utf-8")
    change = _apply(demo, rb.copy_plot(_raw(demo), "T3:miaou", "miaou_c", source_text=with_comment))
    copied = (demo.parent / DEMO / "plots" / "miaou_c.yaml").read_text(encoding="utf-8")
    assert copied.startswith("# why this plot exists: a comment of the author\n") and "# the geom, then the facets" in copied
    assert copied == with_comment.replace('ui_label: "Miaou 🐈"', "ui_label: Miaou 🐈 (copy)")
    assert change.notes == ()                                   # nothing was lost, so nothing to say
    assert plot_file.read_text(encoding="utf-8") == with_comment       # the original is untouched


def test_a_copy_made_without_the_file_says_that_comments_are_not_copied(demo):
    change = change_for(demo, rb.copy_plot(_raw(demo), "T3:miaou", "miaou_d"))
    assert any("comments written in the file of the original are not copied" in n for n in change.notes)
    stale = change_for(demo, rb.copy_plot(_raw(demo), "T3:miaou", "miaou_e", source_text="ui_label: not the plot\n"))
    assert any("not copied" in n for n in stale.notes)          # a text that does not read as the plot is not trusted, and it is said


# -- edge cases

@pytest.mark.parametrize("new_id, reason", [
    ("FastP", "already used"), ("FastP_with_metadata", "already used"), ("metadata_schema", "already used"),
    ("", "Give the new join an id"), ("   ", "Give the new join an id"), ("a/b", "cannot be used"), ("..", "cannot be used"), ("a b", "cannot be used"),
    ("_starts_with_underscore", "starts with a letter or a digit"), ("-starts_with_hyphen", "starts with a letter or a digit"),
    ("9_starts_with_a_digit", None), ("ok-id_2", None),
])
def test_a_join_id_in_use_or_that_is_no_file_name_is_refused_before_anything_is_written(demo, new_id, reason):
    raw, before = _raw(demo), _tree(demo.parent)
    if reason is None:
        rb.new_join(raw, "T1:FastP", new_id, [])           # the form is fine
        return
    with pytest.raises(EditRefused, match=reason):
        change_for(demo, rb.new_join(raw, "T1:FastP", new_id, []))
    assert _tree(demo.parent) == before


def test_a_plot_id_follows_the_form_of_a_recipe_id(demo):
    """The one form of the recipe check (RECIPE_ID_FORM): the id is the file name, so a leading underscore or hyphen is refused for a plot as for a join."""
    raw = _raw(demo)
    for bad in ("_p", "-p", "p q"):
        with pytest.raises(EditRefused, match="cannot be used"):
            rb.new_plot(raw, "T1:FastP", bad, "Quality Control")
        with pytest.raises(EditRefused, match="cannot be used"):
            rb.copy_plot(raw, "T3:miaou", bad)
    rb.new_plot(raw, "T1:FastP", "7p-ok_1", "Quality Control")


def test_the_notes_say_what_the_user_still_writes_and_do_not_claim_that_the_check_will_say_it(demo):
    """The check says nothing for a plot with an empty mapping or a join with no join step (open), so the note of the change is the only word."""
    raw = _raw(demo)
    join_note = " ".join(rb.new_join(raw, "T1:FastP", "FastP_Quast", ["Quast"]).notes)
    plot_note = " ".join(rb.new_plot(raw, "T1:FastP", "bare", "Quality Control").notes)
    assert "no step yet" in join_note and "write the steps that join FastP + Quast" in join_note
    assert "no mapping yet" in plot_note and "which column is x" in plot_note
    for note in (join_note, plot_note):
        assert "check" not in note.lower()
    assert rb.new_plot(raw, "T1:FastP", "mapped", "Quality Control", mapping={"x": "a"}).notes == ()      # nothing to say when a mapping is given


def test_a_plot_id_in_use_in_another_group_is_refused(demo):
    raw = _raw(demo)
    with pytest.raises(EditRefused, match="already used"):
        rb.new_plot(raw, "T1:FastP", "miaou", "Quality Control")
    with pytest.raises(EditRefused, match="already used"):
        rb.copy_plot(raw, "T3:miaou", "amr_heatmap")


@pytest.mark.parametrize("others, reason", [
    (["nowhere"], "not a table of this recipe"), (["FastP_with_metadata"], "not a table of this recipe"),      # a join is no ingredient (J04)
    (["Quast", "Quast"], "listed twice"), (["FastP"], "listed twice"),                                          # the base is already there
])
def test_a_join_reads_tables_that_exist_once_each(demo, others, reason):
    with pytest.raises(EditRefused, match=reason):
        rb.new_join(_raw(demo), "T1:FastP", "x", others)


def test_the_metadata_may_be_an_ingredient_but_never_the_base(demo):
    raw = _raw(demo)
    assert "metadata_schema" in rb.join_candidates(raw, "T1:FastP") and "FastP" not in rb.join_candidates(raw, "T1:FastP")
    assert [i["dataset_id"] for i in rb.new_join(raw, "T1:FastP", "fm", ["metadata_schema"]).edits[1].value["ingredients"]] == ["FastP", "metadata_schema"]
    with pytest.raises(EditRefused, match="metadata table is not a place"):
        rb.new_join(raw, "T1:metadata_schema", "bad", ["FastP"])


def test_a_group_that_does_not_exist_is_refused_unless_a_label_makes_it(demo):
    raw = _raw(demo)
    with pytest.raises(EditRefused, match="does not exist.*Quality Control"):
        rb.new_plot(raw, "T1:FastP", "p1", "Brand new")
    with pytest.raises(EditRefused, match="does not exist"):
        rb.new_plot(raw, "T1:FastP", "p1", "Brand new", group_label="  ")
    change = _apply(demo, rb.new_plot(raw, "T1:FastP", "p1", "Brand_new", group_label="Brand new group"))
    after = _raw(demo)["analysis_groups"]
    assert list(after)[-1] == "Brand_new" and after["Brand_new"]["ui_label"] == "Brand new group" and list(after["Brand_new"]["plots"]) == ["p1"]
    assert "new group Brand_new" in change.what


def test_a_recipe_with_no_joins_key_an_empty_one_or_none_gets_its_first_join(tmp_path):
    for shape in ("absent", "empty", "none"):
        folder = tmp_path / shape
        folder.mkdir()
        path = small_recipe(folder, joins=False)
        text = path.read_text(encoding="utf-8")
        if shape == "absent":
            assert "joins" not in _raw(path)
        elif shape == "empty":
            path.write_text(text.replace("analysis_groups:", "joins: {}\nanalysis_groups:", 1), encoding="utf-8")
        else:
            path.write_text(text.replace("analysis_groups:", "joins:\nanalysis_groups:", 1), encoding="utf-8")
        _apply(path, rb.new_join(_raw(path), "T1:samples", "S_R", ["reads"]))
        raw = _raw(path)
        assert list(raw["joins"]) == ["S_R"] and raw["joins"]["S_R"]["tier1"] == {"steps": []}
        assert _lines_in_order(text.split("analysis_groups:")[0], path.read_text(encoding="utf-8")) or shape != "absent"


def test_the_first_plot_of_a_recipe_with_no_group_needs_a_group_label(tmp_path):
    path = small_recipe(tmp_path, groups=False)
    raw = _raw(path)
    assert raw["analysis_groups"] == {}
    with pytest.raises(EditRefused, match="does not exist"):
        rb.new_plot(raw, "T1:C", "first", "main")
    _apply(path, rb.new_plot(raw, "T1:C", "first", "main", group_label="Main", mapping={"x": "year"}))
    assert _plot(_raw(path), "first")["target_dataset"] == "C"


def test_a_refused_branch_writes_nothing_and_a_half_made_one_is_never_left(demo):
    """The new file and the new entry are one change: when the second part is refused the first is not written, and a file that exists is not replaced."""
    before = _tree(demo.parent)
    with pytest.raises(EditRefused):
        change_for(demo, Compound((AddFile(f"{DEMO}/plots/new_one.yaml", "ui_label: x\n"), AddKey(("analysis_groups", "nowhere", "plots"), "n", Include("a"))), "x"))
    assert _tree(demo.parent) == before
    with pytest.raises(EditRefused, match="exists already"):
        change_for(demo, Compound((AddFile(f"{DEMO}/plots/miaou.yaml", "x: 1\n"),), "x"))
    assert _tree(demo.parent) == before
    with pytest.raises(EditRefused, match="nothing to change"):
        change_for(demo, Compound((), "nothing"))
    with pytest.raises(EditRefused, match="does not hold another"):
        change_for(demo, Compound((Compound((), "inner"),), "outer"))


def test_a_fragment_file_that_exists_stops_the_branch_and_names_it(demo):
    (demo.parent / DEMO / "assembly" / "FastP_Quast_assembly.yaml").write_text("steps: []\n", encoding="utf-8")
    with pytest.raises(EditRefused, match="exists already"):
        change_for(demo, rb.new_join(_raw(demo), "T1:FastP", "FastP_Quast", ["Quast"]))


def test_the_compound_change_holds_each_file_from_before_the_first_edit_to_after_the_last(demo):
    change = change_for(demo, rb.new_plot(_raw(demo), "T1:FastP", "one_more", "Quality Control"))
    by_name = {fc.file.name: fc for fc in change.files}
    assert by_name["one_more.yaml"].before is None and by_name[demo.name].before == demo.read_bytes()
    assert b"one_more: !include" in by_name[demo.name].after and by_name["one_more.yaml"].after.startswith(b"ui_label:")
    assert change.what.startswith("branch from the end of FastP")
    # computing writes nothing
    assert not (demo.parent / DEMO / "plots" / "one_more.yaml").exists()


def test_a_shared_fragment_is_not_changed_by_a_branch_that_would_edit_it(demo):
    """Branching writes new files and adds to the recipe file; it never edits an included fragment. Copying steps into a shared fragment is told."""
    raw = _raw(demo)
    places = include_places(demo)
    shared = [f for f, p in places.items() if len(p) > 1 and f.parent.name == "input_fields"]
    assert shared, "the demo shares a fields file between two tables"
    change = change_for(demo, rb.new_plot(raw, "T1:Summary", "on_summary", "Quality Control"))
    assert {fc.file.name for fc in change.files} == {demo.name, "on_summary.yaml"}


# -- "Copy steps to ..." (an ordinary edit, not a branch)

def test_copy_steps_is_not_a_branch_action():
    assert rb.copy_steps.__name__ not in rb.BRANCH_ACTIONS and rb.COPY_PLOT == "copy_plot"
    with pytest.raises(EditRefused, match="not a branch action"):
        rb.branch_edit({}, "copy_steps", "T1:x")


def _steps_of(raw: dict, table: str, tier: str):
    held = raw["data_schemas"][table].get(tier)
    return None if held is None else held.get("steps")


def test_copy_all_steps_to_a_tier_that_is_not_written_yet(demo):
    raw = _raw(demo)
    source = _steps_of(raw, "MLST", "tier1")
    assert raw["data_schemas"]["Bracken"].get("tier2") is None and source
    change = _apply(demo, rb.copy_steps(raw, "T1:MLST", "T2:Bracken"))
    assert _steps_of(_raw(demo), "Bracken", "tier2") == source
    assert _steps_of(_raw(demo), "Bracken", "tier1") == _steps_of(raw, "Bracken", "tier1")
    assert any("repeated work" in n for n in change.notes) and change.what == f"copy {len(source)} steps from the tier 1 of MLST to the tier 2 of Bracken"


def test_copy_some_steps_in_the_order_given_at_a_position_and_keep_what_was_there(demo):
    raw = _raw(demo)
    source = _steps_of(raw, "ResFinder", "tier1")
    target_before = _steps_of(raw, "MLST", "tier1")
    assert len(source) >= 3 and len(target_before) == 3
    old_text = (demo.parent / DEMO / "wrangling" / "MLST_wrangling.yaml").read_text(encoding="utf-8")
    _apply(demo, rb.copy_steps(raw, "T1:ResFinder", "T1:MLST", steps=[2, 0], at=1))
    after = _steps_of(_raw(demo), "MLST", "tier1")
    assert after == target_before[:1] + [source[2], source[0]] + target_before[1:]
    assert _lines_in_order(old_text, (demo.parent / DEMO / "wrangling" / "MLST_wrangling.yaml").read_text(encoding="utf-8"))   # the comments of the target stay


def test_a_compound_change_holds_the_bytes_before_its_first_edit_when_several_edits_touch_one_file(demo):
    """Three steps copied into a tier that has steps are three inserts into one file: the change must say what the file was BEFORE the first one
    (the journal compares it with the disk), not what it was before the last."""
    raw = _raw(demo)
    target = demo.parent / DEMO / "wrangling" / "MLST_wrangling.yaml"
    change = change_for(demo, rb.copy_steps(raw, "T1:ResFinder", "T1:MLST", steps=[0, 1, 2], at=0))
    assert [fc.file for fc in change.files] == [target]
    assert change.files[0].before == target.read_bytes() and change.files[0].after != change.files[0].before


def test_copy_steps_to_the_end_by_default_and_to_a_plot_s_tier_3(demo):
    raw = _raw(demo)
    source = _steps_of(raw, "MLST", "tier1")
    _apply(demo, rb.copy_steps(raw, "T1:MLST", "T3:miaou", steps=[0]))
    plot = _plot(_raw(demo), "miaou")
    assert plot["tier3"] == {"steps": [source[0]]}
    _apply(demo, rb.copy_steps(_raw(demo), "T1:MLST", "T3:miaou", steps=[1]))
    assert _plot(_raw(demo), "miaou")["tier3"]["steps"] == [source[0], source[1]]


def test_copy_steps_into_a_tier_that_is_written_with_no_steps_key_or_with_an_empty_flow_list(tmp_path):
    path = small_recipe(tmp_path)
    text = path.read_text(encoding="utf-8")
    assert "steps: []" in text
    raw = _raw(path)
    assert raw["data_schemas"]["reads"]["tier1"] == {"steps": []}
    _apply(path, rb.copy_steps(raw, "T1:samples", "T1:reads"))                       # into `steps: []`
    assert _raw(path)["data_schemas"]["reads"]["tier1"]["steps"] == [HEAD]
    _apply(path, rb.copy_steps(_raw(path), "T1:samples", "T2:reads"))                # into a tier 2 that is not written
    assert _raw(path)["data_schemas"]["reads"]["tier2"] == {"steps": [HEAD]}
    path.write_text(path.read_text(encoding="utf-8").replace("    tier2:\n      steps:\n      - action: polars_head\n        n: 3\n", "    tier2: {}\n", 1), encoding="utf-8")
    assert _raw(path)["data_schemas"]["reads"]["tier2"] == {}
    _apply(path, rb.copy_steps(_raw(path), "T1:samples", "T2:reads"))                # into a tier written with no steps key
    assert _raw(path)["data_schemas"]["reads"]["tier2"] == {"steps": [HEAD]}


def test_copy_steps_refuses_what_cannot_be_copied_and_names_the_limit(demo):
    raw = _raw(demo)
    n = len(_steps_of(raw, "MLST", "tier1"))
    with pytest.raises(EditRefused, match="no step to copy"):
        rb.copy_steps(raw, "T2:FastP", "T1:Bracken")                 # an empty tier 2
    with pytest.raises(EditRefused, match=f"has {n} step"):
        rb.copy_steps(raw, "T1:MLST", "T1:Bracken", steps=[n])
    with pytest.raises(EditRefused, match="no step at position"):
        rb.copy_steps(raw, "T1:MLST", "T1:Bracken", steps=[-1])
    with pytest.raises(EditRefused, match="at least one"):
        rb.copy_steps(raw, "T1:MLST", "T1:Bracken", steps=[])
    with pytest.raises(EditRefused, match="between 1 and"):
        rb.copy_steps(raw, "T1:MLST", "T1:Bracken", at=999)
    with pytest.raises(EditRefused, match="file as read"):
        rb.copy_steps(raw, "DS:FastP", "T1:Bracken")
    with pytest.raises(EditRefused, match="not a place"):
        rb.copy_steps(raw, "T1:nope", "T1:Bracken")


def test_copy_steps_into_a_shared_fragment_is_told_unless_the_user_chooses_to_change_all(tmp_path):
    folder = tmp_path
    schemas = {"a": minimal_schema({"id": "String"}, table_id="a", tier1=[HEAD]), "b": minimal_schema({"id": "String"}, table_id="b"),
               "c": minimal_schema({"id": "String"}, table_id="c")}
    schemas["b"]["tier1"] = Include("shared/b_c_tier1.yaml")
    schemas["c"]["tier1"] = Include("shared/b_c_tier1.yaml")
    path = folder / "sh.yaml"
    path.write_text(recipe_text(minimal_recipe("sh", schemas=schemas, joins={}, plots={})), encoding="utf-8")
    (folder / "shared").mkdir()
    (folder / "shared" / "b_c_tier1.yaml").write_text("steps: []\n", encoding="utf-8")
    raw = _raw(path)
    with pytest.raises(SharedFragment) as shared:
        change_for(path, rb.copy_steps(raw, "T1:a", "T1:b"))
    assert "c" in str(shared.value.places) or shared.value.places
    change = _apply(path, rb.copy_steps(raw, "T1:a", "T1:b"), change_shared=True)
    assert [fc.file.name for fc in change.files] == ["b_c_tier1.yaml"]
    after = _raw(path)["data_schemas"]
    assert after["b"]["tier1"]["steps"] == [HEAD] and after["c"]["tier1"]["steps"] == [HEAD]      # both read the file: that is what "shared" means


def test_a_copied_join_step_outside_tier_1_is_the_checkers_to_judge_not_the_copy_s(demo):
    """The copy writes what was asked; the check says the rest (ST05: a join step belongs to a tier 1)."""
    raw = _raw(demo)
    source_place = next(f"T1:{j}" for j, body in raw["joins"].items() if any(s.get("action") == "polars_join" for s in (body["tier1"]["steps"] or [])))
    before = _problems(demo)
    _apply(demo, rb.copy_steps(raw, source_place, "T3:miaou", steps=[next(i for i, s in enumerate(_steps(raw, source_place)) if s.get("action") == "polars_join")]))
    assert any(code == "ST05" for (code, _, _) in _problems(demo) - before)


def _steps(raw: dict, place: str):
    return raw["joins"][place.split(":")[1]]["tier1"]["steps"]


GROUP_IDS = ["Quality Control", "Cat \U0001f431", "yes", "no", "null", "on", "#tag", "- dash", "&anchor", "123", "it's", "!bang", "a  b"]


@pytest.mark.parametrize("gid", GROUP_IDS)
def test_a_free_text_group_id_is_made_filled_and_read_back_with_the_same_id(tmp_path, gid):
    """D-1305 (carried from the test of the retired group manager of the old BLUEPRINT, BP-S21): a group id that YAML must quote is written quoted,
    a second plot is added to that group by its key, and the file reads back with the same id and both plots; another group beside it stays empty of them."""
    path = small_recipe(tmp_path, groups=False)
    _apply(path, rb.new_plot(_raw(path), "T1:C", "p1", gid, group_label="Label", mapping={"x": "year"}))
    assert list(_raw(path)["analysis_groups"]) == [gid]
    _apply(path, rb.new_plot(_raw(path), "T1:C", "p_other", "Other", group_label="Other", mapping={"x": "year"}))
    _apply(path, rb.new_plot(_raw(path), "T1:C", "p2", gid, mapping={"x": "year"}))
    groups = _raw(path)["analysis_groups"]
    assert list(groups) == [gid, "Other"]
    assert sorted(groups[gid]["plots"]) == ["p1", "p2"] and list(groups["Other"]["plots"]) == ["p_other"]
