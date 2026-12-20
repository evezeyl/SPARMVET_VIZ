"""A fault of the recipe is told as the recipe's, with and without audit steps (FROM-EXPORT-FIX, third round).

A named T2 `u2` that no plot reads has an own step that names a missing column. Without an audit step the export is made and the place has its `_ERROR.txt`. With an audit step at
ANOTHER place the export is made the same way. When an audit step is written at the faulty place, or below it, that step cannot be judged: nothing is exported and the notice says
the recipe is at fault (never "remove the step"). A fault that an audit step causes stays as it was (`test_export_audit_failures.py`).

Mutation index (each seen failing): MUTATION R1 `check_reads` keeps every recipe fault as a blocker (the export is refused though no audit step is judged on the place); MUTATION R2 it drops
every recipe fault (an audit step written at the faulty place is exported as if it had been judged).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_recipe_fault.py -q
"""
import io
import zipfile

import pytest

from app.modules.export_audit_check import StepFailure, blocked_audit_notice
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.test_export_audited_tables import _fresh_cache, step, world_of  # noqa: F401 (the fixture is used by name)
from app.tests.test_export_download_path import _download_function, _run
from utils.table_keys import clear_data_analysis_recipe_cache

BAD = '{action: polars_select, exprs: [not_a_column]}'


def world_with_faulty_u2(root, *, t3_below=False):
    world = world_of(root, False)
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    text = recipe.read_text()
    line = next(l for l in text.splitlines() if l.strip().startswith("c_t2:"))
    add = f"\n      u2: {{ui_label: Unread, from: C, steps: [{BAD}]}}"
    if t3_below:
        add += "\n    tier3:\n      v3: {ui_label: Below u2, from: u2, steps: []}" if "    tier3:" not in text else ""
    text = text.replace(line, line + add, 1)
    if t3_below and "      v3:" not in text:
        text = text.replace("      p_steps_t3:", "      v3: {ui_label: Below u2, from: u2, steps: []}\n      p_steps_t3:", 1)
    recipe.write_text(text)
    clear_data_analysis_recipe_cache()
    return world


def exported(root, monkeypatch, nodes, **kw):
    world = world_with_faulty_u2(root, **kw)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes)))
    return zipfile.ZipFile(io.BytesIO(yielded[0]))


def error_files(archive):
    return [n for n in archive.namelist() if "u2" in n and n.endswith("_ERROR.txt")]


def test_without_audit_steps_the_export_is_made_and_the_place_has_its_error_file(tmp_path, monkeypatch):
    archive = exported(tmp_path, monkeypatch, [])
    assert "EXPORT_NOT_CREATED.txt" not in "".join(archive.namelist())
    assert error_files(archive)


@pytest.mark.parametrize("place", ["T1:T", "T1:C", "T2:c_t2"])
def test_an_audit_step_at_another_place_does_not_stop_the_export_of_a_faulty_place_it_does_not_need(tmp_path, monkeypatch, place):
    archive = exported(tmp_path, monkeypatch, [step(place, op="ne", value=4, reason="a working step")])
    names = archive.namelist()
    assert not any(n.endswith("EXPORT_NOT_CREATED.txt") for n in names), names
    assert error_files(archive), "the place has its ERROR file, as without audit steps"
    readme = next(archive.read(n).decode() for n in names if n.endswith("README.md") or n.endswith("README.txt"))
    assert "u2" in readme, "the README tells the failed place"


@pytest.mark.parametrize("place, kw", [("T2:u2", {}), ("T3:v3", {"t3_below": True})], ids=["step_at_the_faulty_place", "step_below_the_faulty_place"])
def test_an_audit_step_at_or_below_the_faulty_place_cannot_be_judged_and_the_notice_says_the_recipe_is_at_fault(tmp_path, monkeypatch, place, kw):
    archive = exported(tmp_path, monkeypatch, [step(place, reason="keep the higher scores")], **kw)
    place = "T2:u2"       # the faulty place is named, also when the step is below it
    assert archive.namelist() == ["EXPORT_NOT_CREATED.txt"]
    text = archive.read("EXPORT_NOT_CREATED.txt").decode()
    assert "recipe is at fault" in text and place in text
    assert "audit_" in text.split("cannot be judged because of it:")[1].splitlines()[0], "the step that cannot be judged is named"
    assert "not_a_column" in text, "the engine's words"
    assert "BLUEPRINT" in text and "Validate" in text
    assert "remove the step named above" not in text and "not named" not in text and "none found" not in text


def test_the_notice_of_a_recipe_fault_and_of_a_step_fault_are_told_apart():
    fault = StepFailure(None, "T2:u2", "column missing", recipe_fault=True, blocks=["audit_1"])
    cause = StepFailure("audit_2", "T1:T", "boom", step_words="filter", reason="r")
    only_fault = blocked_audit_notice([fault])
    assert "remove the step" not in only_fault and "Audit step 1" not in only_fault
    both = blocked_audit_notice([cause, fault])
    assert "remove the step named above" in both and "Fault of the recipe 1" in both


# ------------------------------------------------------------------------------------------------------------------ the other kinds of place (the coordinator's cases)
T1_STEPS = "    tier1: {steps: []}\n"
U_BLOCK = """  U:
    source: {type: local_tsv}
    null_values: []
    strip: false
    completion: {marker: U_not_in_original_data, meaning: no result for this entity}
    input_fields:
      sample_id: {original_name: sample_id, type: String, ui_label: Sample, is_entity_id: true}
      group: {original_name: group, type: String, ui_label: Group}
    tier1: {steps: [""" + BAD + """]}
"""


def faulty_world(root, where):
    """The staged world with one fault of the recipe: `t1` (the table T, read by the join C), `join` (the join C), `unread_t1` (a new table U that nothing reads)."""
    world = world_of(root, False)
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    text = recipe.read_text()
    if where == "t1":
        text = text.replace(T1_STEPS, f"    tier1: {{steps: [{BAD}]}}\n", 1)
    elif where == "join":
        first = text.index(T1_STEPS) + len(T1_STEPS)
        text = text[:first] + text[first:].replace(T1_STEPS, f"    tier1: {{steps: [{BAD}]}}\n", 1)
    elif where == "unread_t1":
        text = text.replace("joins:\n", U_BLOCK + "joins:\n", 1)
        (world.data_dir / "U.tsv").write_text("sample_id\tgroup\nu1\ta\nu2\tb\n")
        data = world.data_analysis_recipes_dir / "tiny.data.yaml"
        data.write_text(data.read_text() + "  U: {path: ../data/U.tsv}\n")
    recipe.write_text(text)
    clear_data_analysis_recipe_cache()
    return world


def exported_faulty(root, monkeypatch, where, nodes):
    world = faulty_world(root, where)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    return zipfile.ZipFile(io.BytesIO(_run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes)))[0]))


# (id, where the fault is, the audit step [place, for_plot], the export is refused, the faulty place the notice names)
KINDS = [
    ("t1_read_by_a_join__step_at_the_t1", "t1", ("T1:T", None), True, "T1:T"),
    ("t1_read_by_a_join__step_below", "t1", ("T2:c_t2", None), True, "T1:T"),
    ("t1_read_by_a_join__one_plot_step_below", "t1", ("T2:c_t2", "p_plain"), True, "T1:T"),
    ("join__step_at_the_t1_above", "join", ("T1:T", None), False, None),
    ("join__step_at_the_join", "join", ("T1:C", None), True, "T1:C"),
    ("join__step_below", "join", ("T2:c_t2", None), True, "T1:C"),
    ("join__one_plot_step_below", "join", ("T2:c_t2", "p_plain"), True, "T1:C"),
    ("unread_t1__step_at_another_table", "unread_t1", ("T1:T", None), False, None),
    ("unread_t1__one_plot_step_beside", "unread_t1", ("T2:c_t2", "p_plain"), False, None),
]


@pytest.mark.parametrize("name, where, at, refused, named", KINDS, ids=[k[0] for k in KINDS])
def test_the_fault_of_each_kind_of_place_is_exported_or_refused_by_the_rule(tmp_path, monkeypatch, name, where, at, refused, named):
    archive = exported_faulty(tmp_path, monkeypatch, where, [step(at[0], op="ne", value=4, reason="a working step", for_plot=at[1])])
    names = archive.namelist()
    if refused:
        assert names == ["EXPORT_NOT_CREATED.txt"], names
        text = archive.read("EXPORT_NOT_CREATED.txt").decode()
        assert "recipe is at fault" in text and f"the place {named} cannot be built" in text, text
        assert "cannot be judged because of it: audit_" in text and "BLUEPRINT" in text and "remove the step named above" not in text
    else:
        assert not any(n.endswith("EXPORT_NOT_CREATED.txt") for n in names), names
        assert any(n.endswith("_ERROR.txt") for n in names), "the failed place has its ERROR file"


def test_without_audit_steps_a_faulty_unread_table_gives_the_same_bundle_kind(tmp_path, monkeypatch):
    archive = exported_faulty(tmp_path, monkeypatch, "unread_t1", [])
    assert not any(n.endswith("EXPORT_NOT_CREATED.txt") for n in archive.namelist())
    assert any(n.endswith("_ERROR.txt") and "U" in n for n in archive.namelist())


def test_the_notice_names_the_faulty_place_above_the_step_not_only_the_place_that_was_read(tmp_path, monkeypatch):
    """The step is at T3 below the unread-by-plot T2 `u2` that is faulty: the notice names `T2:u2`, the place that does not build, not `T3:v3` that was read."""
    archive = exported(tmp_path, monkeypatch, [step("T3:v3", reason="keep the higher scores")], t3_below=True)
    text = archive.read("EXPORT_NOT_CREATED.txt").decode()
    assert "the place T2:u2 cannot be built" in text, text
    assert "T3:v3 cannot be built" not in text


# ------------------------------------------------------------------------------------------------------------------ HOME agrees with the export (the real audit run)
def home_audit(tmp_path):
    from app.modules.audit_view import PlaceAudit
    world = world_with_faulty_u2(tmp_path)
    return PlaceAudit(world.orch, world.anchors, tmp_path / "audit_tables")


def test_home_applies_a_step_elsewhere_and_shows_the_audited_table_though_a_place_no_plot_reads_is_faulty(tmp_path):
    """MUTATION H1 (`run(..., tolerate=False)`, `ensure_original` raising): the whole audit of HOME failed with the engine's words of `u2`, while the export was made."""
    home = home_audit(tmp_path)
    nodes = [step("T1:T", op="ne", value=4, reason="a working step")]
    assert home.place_lazy("tiny", "T1:C", nodes).collect().height > 0
    assert home.plot_lazy("tiny", "p_plain", nodes).collect().height > 0
    assert home.affected_plots("tiny", nodes) is not None


def test_home_refuses_a_step_written_at_the_faulty_place_as_the_export_does(tmp_path):
    from app.modules.audit_view import AUDIT_ERRORS
    home = home_audit(tmp_path)
    with pytest.raises(Exception) as caught:
        home.place_lazy("tiny", "T2:u2", [step("T2:u2", reason="keep the higher scores")]).collect()
    assert "u2" in str(caught.value) and "not_a_column" in str(caught.value)


# ------------------------------------------------------------------------------------------------------------------ a plot that reads a faulty place, a step above it (HOME and the export agree)
def two_plot_world(root):
    """p_plain reads the faulty T2 `u2`; p_steps reads the good chain (c_t2, p_steps_t3). The step is written at T1:T, above both."""
    world = world_with_faulty_u2(root)
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    text = recipe.read_text()
    head, tail = text.split("      p_plain:", 1)
    recipe.write_text(head + "      p_plain:" + tail.replace("from: c_t2", "from: u2", 1))
    clear_data_analysis_recipe_cache()
    return world


def test_home_and_the_export_apply_a_step_above_to_the_good_plot_and_show_the_fault_of_the_other(tmp_path, monkeypatch):
    """MUTATION P1 (the plot loop of `run` without the test of the original): HOME's whole audit failed because p_plain's own table does not build, while the export was made."""
    from app.modules.audit_view import PlaceAudit
    world = two_plot_world(tmp_path)
    nodes = [step("T1:T", op="ne", value=4, reason="a working step")]
    home = PlaceAudit(world.orch, world.anchors, tmp_path / "audit_tables")
    good = home.plot_lazy("tiny", "p_steps", nodes).collect()
    assert good.height > 0, "the good plot is shown audited"
    with pytest.raises(Exception) as caught:
        home.plot_lazy("tiny", "p_plain", nodes).collect()
    assert "u2" in str(caught.value) and "not_a_column" in str(caught.value), "the faulty plot shows the recipe's own words"
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    archive = zipfile.ZipFile(io.BytesIO(_run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes)))[0]))
    names = archive.namelist()
    assert not any(n.endswith("EXPORT_NOT_CREATED.txt") for n in names), names
    assert any(n.endswith("_ERROR.txt") for n in names)
    audited = [n for n in names if n.endswith("_audited.tsv")]
    assert audited, "the export holds the audited tables of the places that build"
    exported_good = archive.read(next(n for n in audited if n.endswith("T1_audited.tsv"))).decode()
    assert exported_good.count("\n") - 1 == home.place_lazy("tiny", "T1:T", nodes).collect().height, "the audited table is the same in HOME and in the export"


def test_a_step_that_breaks_the_good_plot_is_still_refused_and_named_in_home_and_the_export(tmp_path, monkeypatch):
    from app.modules.audit_view import PlaceAudit
    world = two_plot_world(tmp_path)
    nodes = [step("T1:T", column="not_a_column2", reason="breaks the good plot")]
    home = PlaceAudit(world.orch, world.anchors, tmp_path / "audit_tables")
    with pytest.raises(Exception) as caught:
        home.plot_lazy("tiny", "p_steps", nodes).collect()
    assert "audit_" in str(caught.value) and "not_a_column2" in str(caught.value)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    archive = zipfile.ZipFile(io.BytesIO(_run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes)))[0]))
    assert archive.namelist() == ["EXPORT_NOT_CREATED.txt"]
    text = archive.read("EXPORT_NOT_CREATED.txt").decode()
    assert "Audit step 1: audit_" in text and "not_a_column2" in text
