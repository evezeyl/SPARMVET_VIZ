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
from app.shared.build import SESSION_COPY_ADVICE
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


def said_as(node):
    """HOME's name of a place of these worlds in a message (D-1766): "T2: Unread (of C)" for the named T2 `u2`, "T1: <table>" for a table."""
    return {"T2:u2": "T2: Unread (of C)", "T1:metadata_schema": "T1: metadata schema"}.get(node, node.replace(":", ": "))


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
    assert "recipe is at fault" in text and said_as(place) in text
    assert "audit_" in text.split("The audit step")[1].split("cannot be judged because")[0], "the step that cannot be judged is named"
    assert "not_a_column" in text, "the engine's words"
    assert "BLUEPRINT" in text and "Validate" in text
    assert "remove the step named above" not in text and "not named" not in text and "none found" not in text


def test_the_notice_of_a_recipe_fault_and_of_a_step_fault_are_told_apart():
    fault = StepFailure(None, "T2:u2", "column missing", recipe_fault=True, blocks=["audit_1"])
    cause = StepFailure("audit_2", "T1:T", "boom", step_words="filter", reason="r")
    only_fault = blocked_audit_notice([fault])
    assert "remove the step" not in only_fault and "Audit step 1" not in only_fault
    both = blocked_audit_notice([cause, fault])
    assert "remove the step named above" in both and "cannot be judged because T2:u2 cannot be built" in both


# ------------------------------------------------------------------------------------------------------------------ the other kinds of place (the coordinator's cases)
T1_STEPS = "    tier1: {steps: []}\n"
U_BLOCK = """  U:
    source: {type: local_tsv}
    null_values: []
    strip: false
    completion: {marker: U_not_in_original_data, meaning: no result for this entity}
    input_fields:
      sample_id: {original_name: sample_id, type: String, is_entity_id: true}
      group: {original_name: group, type: String}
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
        assert "recipe is at fault" in text and f"the place {said_as(named)} cannot be built" in text, text
        assert "cannot be judged because" in text and "BLUEPRINT" in text and "remove the step named above" not in text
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
    assert "the place T2: Unread (of C) cannot be built" in text, text
    assert "T3: Below u2 (of C) cannot be built" not in text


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
    assert "Unread" in str(caught.value) and "not_a_column" in str(caught.value)


# ------------------------------------------------------------------------------------------------------------------ a plot that reads a faulty place, a step above it (HOME and the export agree)
def two_plot_world(root):
    """p_plain reads the faulty T2 `u2`; p_steps reads the good chain (c_t2, p_steps_t3). The step is written at T1: T, above both."""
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
    assert "Unread" in str(caught.value) and "not_a_column" in str(caught.value), "the faulty plot shows the recipe's own words"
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


def test_a_plot_that_cannot_be_drawn_is_not_listed_among_the_plots_reached_and_the_readme_and_the_report_say_why(tmp_path, monkeypatch):
    """P4. MUTATION P4: `audited_plots -= set(_undrawn)` removed: p_plain is listed as reached by the step though it was not drawn."""
    world = two_plot_world(tmp_path)
    nodes = [step("T1:T", op="ne", value=4, reason="a working step")]
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    archive = zipfile.ZipFile(io.BytesIO(_run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes)))[0]))
    readme = archive.read(next(n for n in archive.namelist() if n.endswith("README.txt"))).decode()
    reached = readme.split("Plots reached by audit steps", 1)[1].split("Plots NOT drawn", 1)[0]
    assert "p_steps" in reached and "p_plain" not in reached
    assert "Plots NOT drawn, because the table they read cannot be built (the recipe is at fault there, not an audit step):" in readme
    assert "(p_plain): " in readme.split("Plots NOT drawn", 1)[1] and "not_a_column" in readme.split("Plots NOT drawn", 1)[1]
    report = archive.read(next(n for n in archive.namelist() if n.endswith("report.qmd"))).decode()
    assert "Not drawn, because the table they read cannot be built (the recipe is at fault there, not an audit step)" in report and "p_plain" in report.split("Not drawn, because", 1)[1]


# ------------------------------------------------------------------------------------------------------------------ a look-up table and the metadata table that do not build
def table_world(root, kind, bad=True):
    """The staged world where the join C also reads a table `L`: `lookup` (additional_datasets_schemas) or `metadata` (metadata_schema, left-joined from the data table, J16). `L` has a step that fails."""
    world = world_of(root, False)
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    text = recipe.read_text()
    fields = ("    input_fields:\n      sample_id: {original_name: sample_id, type: String, is_entity_id: true}\n"
              "      note: {original_name: note, type: String}\n")
    body = (f"    source: {{type: local_tsv}}\n    null_values: []\n    strip: false\n    completion: {{marker: L_not_in_original_data, meaning: no row}}\n{fields}"
            f"    tier1: {{steps: [{BAD if bad else ''}]}}\n")
    block = ("additional_datasets_schemas:\n  L:\n" + body) if kind == "lookup" else ("metadata_schema:\n  ui_label: Metadata\n" + "".join(l[2:] + "\n" for l in body.splitlines()))
    right = "L" if kind == "lookup" else "metadata_schema"
    text = text.replace("joins:\n", block + "joins:\n", 1)
    text = text.replace("  C:\n    from: [T]\n    tier1: {steps: []}\n",
                        f"  C:\n    from: [T, {right}]\n    tier1: {{steps: [{{action: polars_join, right_ingredient: {right}, 'on': [sample_id], how: left, maintain_order: left_right}}]}}\n", 1)
    recipe.write_text(text)
    (world.data_dir / "L.tsv").write_text("sample_id\tnote\ns1\tx\n")
    data = world.data_analysis_recipes_dir / "tiny.data.yaml"
    data.write_text(data.read_text() + ("  L: {path: ../data/L.tsv}\n" if kind == "lookup" else "  metadata_schema: {path: ../data/L.tsv}\n"))
    clear_data_analysis_recipe_cache()
    return world


@pytest.mark.parametrize("kind, faulty", [("lookup", "T1:L"), ("metadata", "T1:metadata_schema")])
@pytest.mark.parametrize("place, refused", [("T1:T", False), ("T1:C", True), ("T2:c_t2", True)], ids=["step_above", "step_at_the_join_below", "step_two_below"])
def test_a_lookup_or_metadata_table_that_does_not_build_is_the_recipes_fault_in_the_same_words_as_for_any_other_table(tmp_path, monkeypatch, kind, faulty, place, refused):
    world = table_world(tmp_path, kind)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    nodes = [step(place, op="ne", value=4, reason="a working step")]
    archive = zipfile.ZipFile(io.BytesIO(_run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes)))[0]))
    names = archive.namelist()
    if refused:
        assert names == ["EXPORT_NOT_CREATED.txt"], names
        text = archive.read("EXPORT_NOT_CREATED.txt").decode()
        assert f"the place {said_as(faulty)} cannot be built" in text and "cannot be judged because" in text and "removing an audit step does not help" in text, text
    else:
        assert not any(n.endswith("EXPORT_NOT_CREATED.txt") for n in names), names


@pytest.mark.parametrize("kind", ["lookup", "metadata"])
def test_a_good_lookup_or_metadata_table_changes_nothing_in_the_export_with_a_step(tmp_path, monkeypatch, kind):
    world = table_world(tmp_path, kind, bad=False)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    archive = zipfile.ZipFile(io.BytesIO(_run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, [step("T1:C", op="ne", value=4, reason="r")])))[0]))
    assert not any(n.endswith("EXPORT_NOT_CREATED.txt") or n.endswith("_ERROR.txt") for n in archive.namelist()), archive.namelist()


# ------------------------------------------------------------------------------------------------------------------ the matrix: fault at each kind of place x step beside, above, at, below
import polars as pl                                                                  # noqa: E402

from app.tests.plot_table_world import DATA                                          # noqa: E402

FAULT_PLACE = {"u2": "T2:u2", "t1": "T1:T", "join": "T1:C"}
# the places an audit step is written at, and which of them are at or below the faulty place (so the step cannot be judged): written out, not derived from the code
BLOCKED = {"u2": {"T2:u2"}, "t1": {"T1:T", "T1:C", "T2:c_t2", "T2:u2"}, "join": {"T1:C", "T2:c_t2", "T2:u2"}, "unread_t1": set()}
STEP_PLACES = ["T1:T", "T1:C", "T2:c_t2", "T2:u2"]


def matrix_world(root, where):
    if where == "u2":
        return world_with_faulty_u2(root)
    world = faulty_world(root, where)
    if where in ("t1", "join"):         # a plot that is not faulty cannot exist below a faulty T1 or join; u2 is added good so that a step can be written there
        recipe = world.data_analysis_recipes_dir / "tiny.yaml"
        text = recipe.read_text()
        line = next(l for l in text.splitlines() if l.strip().startswith("c_t2:"))
        recipe.write_text(text.replace(line, line + "\n      u2: {ui_label: Unread, from: C, steps: []}", 1))
        clear_data_analysis_recipe_cache()
    return world


def matrix_cases():
    cases = []
    for where in BLOCKED:
        for place in STEP_PLACES:
            if place == "T2:u2" and where == "unread_t1":
                continue
            cases.append((where, place))
    return cases


@pytest.mark.parametrize("where, place", matrix_cases(), ids=[f"{w}__step_{p}" for w, p in matrix_cases()])
def test_matrix_home_and_the_export_give_the_same_verdict_and_words_and_the_same_tables(tmp_path, monkeypatch, where, place):
    """MUTATION M1 (the probe of `fails_without_audit` for a table never fails: `original_builds` always True): the verdict or the words of HOME differ (P1). MUTATION M2 (the test of the original
    dropped: a failure is always the recipe's, `recipe_fault_of` ignores `original_builds`): a step that breaks a place is swallowed (P2)."""
    from app.modules.audit_view import PlaceAudit
    world = matrix_world(tmp_path, where)
    nodes = [step(place, op="ne", value=4, reason="a working step")]
    blocked = place in BLOCKED[where]
    home = PlaceAudit(world.orch, world.anchors, tmp_path / "audit_tables")
    try:
        home.run_of("tiny", nodes)
        home_refused, home_text = False, ""
    except Exception as error:      # noqa: BLE001 - the verdict and the words are compared
        home_refused, home_text = True, str(error)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    archive = zipfile.ZipFile(io.BytesIO(_run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes)))[0]))
    export_refused = archive.namelist() == ["EXPORT_NOT_CREATED.txt"]
    export_text = archive.read("EXPORT_NOT_CREATED.txt").decode() if export_refused else ""
    assert home_refused == export_refused == blocked, (home_refused, export_refused, blocked, home_text[:300])
    if blocked:
        faulty = FAULT_PLACE[where]
        for text in (home_text, export_text):
            assert f"The recipe is at fault, not an audit step: the place {said_as(faulty)} cannot be built" in text, text
            assert f"cannot be judged because {said_as(faulty)} cannot be built" in text and "removing an audit step does not help" in text
            assert "remove the step named above" not in text and "The audit step" in text
    elif where != "t1":
        expected = pl.read_csv(io.StringIO(DATA), separator="\t").filter(pl.col("score") != 4) if place == "T1:T" else None
        audited_home = home.place_lazy("tiny", place, nodes).collect()
        tail = {"T1:T": "/T/T1_audited.tsv", "T1:C": "/C/T1_audited.tsv", "T2:c_t2": "T2_c_t2_audited.tsv", "T2:u2": "T2_u2_audited.tsv"}[place]
        audited_file = next(n for n in archive.namelist() if n.endswith(tail))
        exported = pl.read_csv(io.BytesIO(archive.read(audited_file)), separator="\t")
        assert exported.height == audited_home.height
        if expected is not None:
            assert audited_home.height == expected.height, "the audited table is the plain Polars filter of the data"


# ------------------------------------------------------------------------------------------------------------------ P2: a breakage by the step is never swallowed as the recipe's fault
def test_a_step_that_breaks_an_unread_place_is_named_while_another_unread_place_is_the_recipes_fault(tmp_path, monkeypatch):
    """MUTATION P2 (`recipe_fault_of` without the test that the original builds worse): the step that leaves too few rows for `w2` (sample 4 of 3) was swallowed with the faulty `u2`."""
    from app.modules.audit_view import PlaceAudit
    world = world_with_faulty_u2(tmp_path)
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    text = recipe.read_text()
    line = next(l for l in text.splitlines() if l.strip().startswith("u2:"))
    recipe.write_text(text.replace(line, line + "\n      w2: {ui_label: Sampled, from: C, steps: [{action: polars_sample, n: 4, seed: 1}]}", 1))
    clear_data_analysis_recipe_cache()
    nodes = [step("T1:T", op="ge", value=3, reason="keeps three rows")]
    home = PlaceAudit(world.orch, world.anchors, tmp_path / "audit_tables")
    with pytest.raises(Exception) as caught:
        home.run_of("tiny", nodes)
    assert "audit_" in str(caught.value) and "at T1: T cannot be applied" in str(caught.value), str(caught.value)[:300]
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    archive = zipfile.ZipFile(io.BytesIO(_run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes)))[0]))
    assert archive.namelist() == ["EXPORT_NOT_CREATED.txt"]
    text = archive.read("EXPORT_NOT_CREATED.txt").decode()
    assert "Audit step 1: audit_" in text and "remove the step named above" in text, text[:400]


# ------------------------------------------------------------------------------------------------------------------ P3: a fault of the machine is never the recipe's
@pytest.mark.parametrize("where", ["ensure_original", "copy_table", "plot"])
def test_a_failure_of_the_machine_at_a_place_no_step_needs_is_raised_not_left_out(tmp_path, monkeypatch, where):
    """MUTATION P3 (no `failure_kind` in the branches that leave a place out): the disk-full error was left out of HOME's run and the other places were shown as if all were well."""
    import errno
    from app.modules.audit_view import PlaceAudit
    world = world_with_faulty_u2(tmp_path)          # u2 is the faulty place; the machine fails while it is built
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    recipe.write_text(recipe.read_text().replace(BAD, "{action: polars_with_columns, named_exprs: {x: pl.lit(1)}}", 1))      # u2 is good: only the machine fails
    clear_data_analysis_recipe_cache()
    from app.modules.orchestrator import DataOrchestrator
    real = DataOrchestrator.materialize_tier2

    def failing(self, recipe_id, place_id, *args, **kwargs):
        if place_id == "u2":
            raise OSError(errno.ENOSPC, "No space left on device")
        return real(self, recipe_id, place_id, *args, **kwargs)

    monkeypatch.setattr(DataOrchestrator, "materialize_tier2", failing)
    home = PlaceAudit(world.orch, world.anchors, tmp_path / "audit_tables")
    with pytest.raises(OSError):
        home.run_of("tiny", [step("T1:T", op="ne", value=4, reason="a working step")])


def test_a_data_file_that_changes_between_two_audit_runs_gives_tables_equal_to_plain_polars_of_the_new_data(tmp_path):
    """The data file changes after the original was built and the audit was run once (a faulty unread place is in the recipe): the next run builds from the new data, never from the stored old one."""
    from app.modules.audit_view import PlaceAudit
    world = world_with_faulty_u2(tmp_path)
    nodes = [step("T1:T", op="ne", value=4, reason="a working step")]
    home = PlaceAudit(world.orch, world.anchors, tmp_path / "audit_tables")
    assert home.place_lazy("tiny", "T1:T", nodes).collect().height == 4
    new = DATA + "s6\tA\t6\ns7\tB\t4\n"
    world.write_data(new)
    home.forget()
    got = home.place_lazy("tiny", "T1:T", nodes).collect()
    expected = pl.read_csv(io.StringIO(new), separator="\t").filter(pl.col("score") != 4)
    assert sorted(got["sample_id"].to_list()) == sorted(expected["sample_id"].to_list())


def test_in_a_session_copy_the_notice_also_says_how_the_recipe_can_be_corrected(tmp_path, monkeypatch):
    """HOME runs a session's own copy of the recipe: "correct the recipe" alone is an advice the user cannot follow there."""
    from app.modules.orchestrator import DataOrchestrator
    monkeypatch.setattr(DataOrchestrator, "runs_a_copy", property(lambda self: True))
    archive = exported(tmp_path, monkeypatch, [step("T2:u2", reason="keep the higher scores")])
    text = archive.read("EXPORT_NOT_CREATED.txt").decode()
    assert "recipe is at fault" in text and text.count(SESSION_COPY_ADVICE) == 1


@pytest.mark.parametrize("where, place, faulty", [("t1", "T1:T", "data_schemas.T.tier1.steps[1]"), ("join", "T1:C", "joins.C.tier1.steps[1]")])
def test_the_notice_of_a_recipe_fault_says_the_file_and_the_line(tmp_path, monkeypatch, where, place, faulty):
    """D-0342 names the check before an audit file is written; the audit step written at the faulty place does not take the line of the step before it away."""
    text = exported_faulty(tmp_path, monkeypatch, where, [step(place, reason="keep")]).read("EXPORT_NOT_CREATED.txt").decode()
    recipe = (tmp_path / "data_analysis_recipes" / "tiny.yaml").read_text().splitlines()
    number = [n for n, line in enumerate(recipe, start=1) if "not_a_column" in line][0]
    assert f"File tiny.yaml, line {number} ({faulty})" in text, text
    assert str(tmp_path) not in text


# ------------------------------------------------------------------------------------------------------------------ two plots of one name
TWIN_PLOT = """      %s:
        ui_label: Twin
        from: %s
        mapping: {x: sample_id}
        layers:
          - name: plotnine_geom_bar
            params: {}
"""


def test_two_plots_of_one_name_are_told_apart_by_id_wherever_the_export_lists_them(tmp_path, monkeypatch):
    """README "Plots reached by audit steps" and "Plots NOT drawn" and the report's "Not drawn" name each plot with its id: two plots of one `ui_label` are two lines that differ."""
    world = world_with_faulty_u2(tmp_path)
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    recipe.write_text(recipe.read_text() + "".join(TWIN_PLOT % pair for pair in (("reach_a", "c_t2"), ("reach_b", "c_t2"), ("undrawn_a", "u2"), ("undrawn_b", "u2"))))
    clear_data_analysis_recipe_cache()
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    nodes = [step("T1:T", op="ne", value=4, reason="a working step")]
    archive = zipfile.ZipFile(io.BytesIO(_run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes)))[0]))
    text = {n.split("/", 1)[-1]: archive.read(n).decode() for n in archive.namelist() if n.split("/", 1)[-1] in ("README.txt", "report.qmd")}
    reached = text["README.txt"].split("Plots reached by audit steps", 1)[1].split("\n\n", 1)[0]
    not_drawn = text["README.txt"].split("Plots NOT drawn", 1)[1].split("\n\n", 1)[0]
    in_report = next(line for line in text["report.qmd"].splitlines() if line.startswith("Not drawn, because"))
    for plot in ("reach_a", "reach_b"):
        assert f"  Twin ({plot}): 1 step(s)" in reached, reached
    for plot in ("undrawn_a", "undrawn_b"):
        assert f"  Twin ({plot}): " in not_drawn, not_drawn
        assert f"Twin ({plot}) (" in in_report.replace(chr(92), ""), in_report      # the report escapes the underscore of an id
