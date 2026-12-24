"""The audited table files of an export, one pair per place (D-1516, D-1612, D-1614, D-1622) and the audit steps of the three tiers in one export.

The real download generator is run headless (as `test_export_download_path.py` runs it) on the staged recipe of `plot_table_world.Tier3World`: the source T, the join C that reads it,
its named T2 `c_t2` (one step of its own), the named T3 `p_steps_t3` (two steps of its own) read by the plot `p_steps`, and the plot `p_plain`, which reads `c_t2`. The audit steps are
nodes written at a place, handed to the export the way HOME hands them (`audit_export_harness.audit_kwargs`: the same `PlaceAudit`).

What is proved:
- an audit step at a place gives, for every place it changes (the place and every place built from it), the audited file beside the original: `T1_audited.tsv` beside `T1.tsv`,
  `T2_<id>_audited.tsv`, `T3_<id>_audited.tsv`; the original file is the file of an export with no audit step, byte for byte;
- a place beside the one the step is written at has no audited file; a step at the named T3 of one plot changes no place before it;
- a step for ONE plot makes a place of its own (a new named T3 when the place before is shared, the node "steps for this plot" `PS_<id>` when a named T3 is shared by two plots) and the
  export writes its audited file; the plot beside it is unchanged, and nothing of the step is left out of the bundle (D-1612, D-1614);
- the audited file equals the audited table the audit copy gives (the table HOME's plot reads): same rows, same columns;
- the audited files do not depend on a mode (D-1622): the export has no mode, and `test_export_unchanged_by_the_view.py` holds the same work exported from the three views;
- README.txt and report.qmd say which file is which and which steps made the difference;
- the steps of the three tiers together are listed in audit_steps.yaml with their places, and no audit recipe is written (D-1311).

Mutation index (each seen failing): MUTATION A1 `_write_audited` writes nothing (the audited files are missing); MUTATION A3 `AuditRun.audited_place_frames` lists every place (a place beside the
step gets an audited file); MUTATION A4 `audited_nodes` uses a kind list without `PS` (the one-plot node has no file).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_audited_tables.py -q
"""
import io
import zipfile

import polars as pl
import pytest

from app.modules.audit_view import PlaceAudit
from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.session_manager import make_audit_step
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.plot_table_world import KEEP_FROM_2, Tier3World
from app.tests.test_export_download_path import _download_function, _run

OTHER_PLOT = """      p_other:
        ui_label: Beside
        description: A second plot on the named T3 of p_steps, so that the named T3 is shared.
        from: p_steps_t3
        mapping: {x: sample_id}
        layers:
          - name: plotnine_geom_bar
            params: {}
"""


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def step(place, column="score", op="ge", value=3, reason="keep the higher scores", for_plot=None):
    node = make_audit_step("filter_row", {"column": column, "op": op, "value": value, "dtype": "Int64", "na": "remove"}, reason=reason, place=place, started_from="subtab_p_plain")
    if for_plot:
        node["for_plot"] = for_plot
    return node


def world_of(root, shared_t3=False):
    world = Tier3World(root, tier2=(KEEP_FROM_2,))
    if shared_t3:
        recipe = world.data_analysis_recipes_dir / "tiny.yaml"
        recipe.write_text(recipe.read_text() + OTHER_PLOT)
        clear_data_analysis_recipe_cache()
    return world


def export(root, monkeypatch, nodes, shared_t3=False, refused=False):
    """The bundle of one export of a fresh world: `{name without the folder of the export: bytes}` and the world."""
    world = world_of(root, shared_t3)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes)))
    archive = zipfile.ZipFile(io.BytesIO(yielded[0]))
    if refused:
        assert "EXPORT_NOT_CREATED.txt" in archive.namelist(), archive.namelist()
        return {n.split("/", 1)[-1]: archive.read(n) for n in archive.namelist()}, world
    assert "EXPORT_NOT_CREATED.txt" not in archive.namelist(), archive.namelist()
    return {n.split("/", 1)[-1]: archive.read(n) for n in archive.namelist()}, world


def tsv(members, name):
    return pl.read_csv(io.BytesIO(members[name]), separator="\t", infer_schema_length=0)


def audited_names(members):
    return sorted(n for n in members if n.endswith("_audited.tsv"))


def home_table(world, nodes, plot):
    audit = PlaceAudit(world.orch, world.root / "user" / "anchors", world.root / "user" / "audit_anchors")
    lazy = audit.plot_lazy("tiny", plot, nodes)
    return None if lazy is None else lazy.collect()      # None: no audit step reaches the plot, it is drawn from the original


def test_a_step_at_a_table_gives_the_audited_file_of_every_place_it_changes_beside_its_original(tmp_path, monkeypatch):
    plain, _ = export(tmp_path / "plain", monkeypatch, [])
    members, _ = export(tmp_path / "audit", monkeypatch, [step("T1:T", op="ne", value=4, reason="s4 failed")])
    assert audited_names(plain) == [], "no step, no audited file"
    assert audited_names(members) == ["C/T1_audited.tsv", "C/T2_c_t2_audited.tsv", "C/T3_p_steps_t3_audited.tsv", "T/T1_audited.tsv"], "the place and every place built from it"
    for name in ("T/T1", "C/T1", "C/T2_c_t2", "C/T3_p_steps_t3"):
        original, audited = tsv(members, f"{name}.tsv"), tsv(members, f"{name}_audited.tsv")
        assert original.height > audited.height > 0, name
        assert "s4" in original["sample_id"].to_list() and "s4" not in audited["sample_id"].to_list()
        assert audited.columns == original.columns
        assert members[f"{name}.tsv"] == plain[f"{name}.tsv"], "the original file is what an export with no audit step writes"


def test_a_step_at_a_named_t2_changes_that_place_and_what_is_built_from_it_and_not_the_tier_1(tmp_path, monkeypatch):
    members, _ = export(tmp_path, monkeypatch, [step("T2:c_t2", value=4)])
    assert audited_names(members) == ["C/T2_c_t2_audited.tsv", "C/T3_p_steps_t3_audited.tsv"], "tier 1 of C is the original's: no audited tier 1"
    assert "C/T1_audited.tsv" not in members["README.txt"].decode()


def test_a_step_at_the_named_t3_of_a_plot_changes_no_place_before_it(tmp_path, monkeypatch):
    members, _ = export(tmp_path, monkeypatch, [step("T3:p_steps_t3", value=4)])
    assert audited_names(members) == ["C/T3_p_steps_t3_audited.tsv"]
    assert tsv(members, "C/T3_p_steps_t3_audited.tsv").height < tsv(members, "C/T3_p_steps_t3.tsv").height


def test_the_audited_file_equals_the_audited_table_the_audit_copy_gives_for_the_plot(tmp_path, monkeypatch):
    nodes = [step("T1:T", op="ne", value=4)]
    members, world = export(tmp_path, monkeypatch, nodes)
    for plot, name in (("p_steps", "C/T3_p_steps_t3_audited.tsv"), ("p_plain", "C/T2_c_t2_audited.tsv")):
        home = home_table(world, nodes, plot)                      # the table HOME's plot reads in Audit mode
        exported = tsv(members, name)
        assert exported.columns == home.columns, plot
        assert exported["sample_id"].to_list() == home["sample_id"].cast(pl.String).to_list(), plot


# -------------------------------------------------------------------------------------- a step for ONE plot (D-1612, D-1614)
def test_a_step_for_one_plot_of_a_shared_place_makes_a_place_of_its_own_and_the_plot_beside_it_is_unchanged(tmp_path, monkeypatch):
    """p_plain reads the named T2 `c_t2`, which the named T3 of p_steps also reads: a step for p_plain only is written at a place of its own (a new named T3)."""
    import yaml
    reason = "this plot only, drop the low scores"
    node = step("T2:c_t2", value=4, reason=reason, for_plot="p_plain")
    members, world = export(tmp_path, monkeypatch, [node])
    made = [n for n in audited_names(members) if "audit_for_p_plain" in n]
    assert len(made) == 1, audited_names(members)
    audited, original = tsv(members, made[0]), tsv(members, "C/T2_c_t2.tsv")
    assert 0 < audited.height < original.height, "the plot's own table is the original with the step applied"
    assert audited_names(members) == made, "the places p_steps reads are not audited: the plot beside it is unchanged"
    home = home_table(world, [node], "p_plain")
    assert audited["sample_id"].to_list() == home["sample_id"].cast(pl.String).to_list() and audited.columns == home.columns
    (entry,) = yaml.safe_load(members["audit_steps.yaml"])["steps_by_place"]
    assert entry["id"] == node["id"] and entry["reason"] == reason
    assert reason in members["report.qmd"].decode() and reason in members["README.txt"].decode()
    assert made[0] in members["README.txt"].decode()


def test_a_step_written_at_a_made_place_is_named_as_home_names_it_in_the_report_the_readme_and_the_steps_words(tmp_path, monkeypatch):
    """D-1766: the step is stored AT the place the audit made. Text a person reads says its name; the values a program reads keep its id."""
    import yaml
    made_place, name = "T3:audit_for_p_plain", "T3: steps for this plot (of C)"
    node = {**step(made_place, value=4, reason="a step at the made place", for_plot="p_plain"), "user_verified": True, "decision_places": [made_place]}
    members, _world = export(tmp_path, monkeypatch, [node])
    readme, report = members["README.txt"].decode(), members["report.qmd"].decode()
    (entry,) = yaml.safe_load(members["audit_steps.yaml"])["steps_by_place"]
    assert entry["written_at"] == made_place and entry["written_at_words"] == name, entry
    assert f"written at 1 of 1 place: {name}" in readme and f"written at 1 of 1 place: {name}" in report
    assert f"written at {name}; it applies to every plot" in report, "the methods text"
    for text in (readme, report):
        assert f": {made_place}" not in text and f"at {made_place}" not in text


def test_a_step_written_at_a_made_place_without_a_plot_of_its_own_is_counted_for_the_plot_that_reads_the_place(tmp_path, monkeypatch):
    """The first step makes the place for p_plain; the second is written AT that place and carries no `for_plot`. It reaches p_plain and no other plot."""
    import yaml
    made_place = "T3:audit_for_p_plain"
    maker = step("T2:c_t2", value=4, reason="this plot only", for_plot="p_plain")
    second = step(made_place, column="score", op="le", value=4, reason="at the made place")
    before = step("T1:T", op="ne", value=1, reason="for every plot")
    members, world = export(tmp_path, monkeypatch, [before, maker, second])
    entries = {e["id"]: e for e in yaml.safe_load(members["audit_steps.yaml"])["steps_by_place"]}
    assert entries[second["id"]]["plots_built_from_it"] == ["p_plain"], entries[second["id"]]
    assert entries[maker["id"]]["plots_built_from_it"] == ["p_plain"]
    alone, _ = export(tmp_path / "alone", monkeypatch, [before])      # no made place in it: the plots of a step at a table of the recipe, and their order, are the same
    (plain_entry,) = yaml.safe_load(alone["audit_steps.yaml"])["steps_by_place"]
    assert sorted(plain_entry["plots_built_from_it"]) == ["p_plain", "p_steps"]
    assert entries[before["id"]]["plots_built_from_it"] == plain_entry["plots_built_from_it"]


def test_a_step_for_one_plot_of_a_shared_named_t3_makes_the_node_steps_for_this_plot_and_exports_its_pair(tmp_path, monkeypatch):
    """MUTATION A4 (a kind list without PS in `audited_nodes`) fails here: the step would be in no file, the science would be hidden."""
    import yaml
    reason = "p_steps only, drop the lowest"
    node = step("T3:p_steps_t3", value=4, reason=reason, for_plot="p_steps")
    members, world = export(tmp_path, monkeypatch, [node], shared_t3=True)
    ps = [n for n in audited_names(members) if "/PS_" in n]
    assert len(ps) == 1 and ps[0].startswith("C/PS_audit_for_p_steps"), audited_names(members)
    audited, original = tsv(members, ps[0]), tsv(members, "C/T3_p_steps_t3.tsv")
    assert 0 < audited.height < original.height
    assert audited_names(members) == ps, "the named T3 and the plot beside it (p_other) are unchanged: no other audited file"
    assert "C/PS_audit_for_p_steps.tsv" not in members, "the node made by the audit has no original"
    home = home_table(world, [node], "p_steps")
    assert audited["sample_id"].to_list() == home["sample_id"].cast(pl.String).to_list()
    assert home_table(world, [node], "p_other") is None, "no audit step reaches p_other: it still reads the unchanged named T3"
    (entry,) = yaml.safe_load(members["audit_steps.yaml"])["steps_by_place"]
    assert entry["id"] == node["id"] and entry["reason"] == reason
    assert reason in members["report.qmd"].decode() and reason in members["README.txt"].decode()
    assert "made by the audit for the plot" in members["README.txt"].decode()


# -------------------------------------------------------------------------------------- the words
def test_readme_and_report_say_which_file_is_which_and_which_steps_made_the_difference(tmp_path, monkeypatch):
    node = step("T1:T", op="ne", value=4, reason="s4 failed")
    members, _ = export(tmp_path, monkeypatch, [node])
    readme, report = members["README.txt"].decode(), members["report.qmd"].decode()
    for text in (readme, report):
        assert "T/T1_audited.tsv" in text and "s4 failed" in text
    assert "T/T1.tsv" in readme and "audited_files" not in readme and "Exploration mode" not in readme


def test_the_steps_of_the_three_tiers_in_one_export_are_listed_with_their_places(tmp_path, monkeypatch):
    import yaml
    nodes = [step("T1:T", column="score", op="ge", value=2, reason="s1 failed"), step("T2:c_t2", column="score", op="le", value=4, reason="s5 failed"),
             step("T3:p_steps_t3", column="score", op="ne", value=3, reason="s3 failed")]
    members, world = export(tmp_path, monkeypatch, nodes)
    home = home_table(world, nodes, "p_steps")
    exported = tsv(members, "C/T3_p_steps_t3_audited.tsv")
    assert exported["sample_id"].to_list() == home["sample_id"].cast(pl.String).to_list() and exported.columns == home.columns
    assert exported["sample_id"].to_list() == ["s4"], "the recipe keeps scores from 3 up (s3, s4, s5); the steps remove s1 (tier 1, no effect), s5 (tier 2) and s3 (tier 3)"
    record = yaml.safe_load(members["audit_steps.yaml"])
    assert [(r["id"], r["written_at"]) for r in record["steps_by_place"]] == [(n["id"], n["place"]) for n in nodes]
    assert audited_names(members) == ["C/T1_audited.tsv", "C/T2_c_t2_audited.tsv", "C/T3_p_steps_t3_audited.tsv", "T/T1_audited.tsv"]


# -------------------------------------------------------------------------------------- no audit recipe in the bundle (D-1311)
def test_an_export_holds_no_audit_recipe_and_its_steps_are_in_the_session_part(tmp_path, monkeypatch):
    """D-1311: the export writes no `audit_recipe/`; the steps are the saved audit steps of the session part (D-1317) and `audit_steps.yaml`."""
    import json
    nodes = [step("T1:T", reason="keep the high scores"), step("T2:c_t2", column="score", op="le", value=4, reason="s5 failed")]
    members, _world = export(tmp_path / "audit", monkeypatch, nodes)
    assert not any(n.startswith("audit_recipe/") for n in members)
    saves = [n for n in members if n.startswith("session/") and "/audits/" in n and n.endswith(".json")]
    assert saves, "the session part holds a save of the audit steps"
    text = members[sorted(saves)[-1]].decode()
    saved_reasons = {step_["reason"] for step_ in json.loads(text)["audit_pipeline"]} if "audit_pipeline" in json.loads(text) else set()
    assert {"keep the high scores", "s5 failed"} <= saved_reasons or all(n["id"] in text for n in nodes)


def test_the_readme_and_the_report_do_not_speak_of_an_audit_recipe_file(tmp_path, monkeypatch):
    members, _ = export(tmp_path, monkeypatch, [step("T1:T")])
    readme, report = members["README.txt"].decode(), members["report.qmd"].decode()
    for text in (readme, report):
        assert "audit_recipe/" not in text and "put the file in the recipes folder" not in text
    assert "session/" in readme.split("Contents:")[1]


def test_no_audit_recipe_in_an_export_with_no_step(tmp_path, monkeypatch):
    members, _ = export(tmp_path / "nostep", monkeypatch, [])
    assert not any(n.startswith("audit_recipe/") for n in members)
    assert "audit_recipe" not in members["README.txt"].decode().replace("audit_recipe_", "")


# -------------------------------------------------------------------------------------- a column drop for ONE plot, alone or beside a filter (review of S6, blocker 1)
def drop(place, column="score", reason="the score is not shown", for_plot=None):
    node = make_audit_step("drop_column", {"column": column}, reason=reason, place=place, started_from="subtab_p_plain")
    if for_plot:
        node["for_plot"] = for_plot
    return node


def test_a_column_drop_for_one_plot_alone_gives_the_made_place_without_the_column_and_leaves_the_plot_beside_it(tmp_path, monkeypatch):
    """A drop for `p_plain` only, at the named T2 that the named T3 of `p_steps` also reads. Before the fix the key-drop check read the plan book of the ORIGINAL recipe, which has no
    entry for the place the audit has just made: PlanBookIncomplete crashed the export."""
    node = drop("T2:c_t2", for_plot="p_plain")
    members, world = export(tmp_path, monkeypatch, [node])
    made = [n for n in audited_names(members) if "audit_for_p_plain" in n]
    assert len(made) == 1 and audited_names(members) == made, audited_names(members)
    assert "score" not in tsv(members, made[0]).columns and "score" in tsv(members, "C/T2_c_t2.tsv").columns
    assert "the score is not shown" in members["audit_steps.yaml"].decode()
    home = home_table(world, [node], "p_plain")
    assert tsv(members, made[0]).columns == home.columns
    assert home_table(world, [node], "p_steps") is None, "no step reaches the plot beside it"


def test_a_filter_and_a_column_drop_for_one_plot_together_both_reach_the_plot_and_not_the_plot_beside_it(tmp_path, monkeypatch):
    nodes = [step("T2:c_t2", value=4, reason="drop low scores for p_plain", for_plot="p_plain"), drop("T2:c_t2", for_plot="p_plain")]
    members, world = export(tmp_path, monkeypatch, nodes)
    made = [n for n in audited_names(members) if "audit_for_p_plain" in n]
    assert len(made) == 1 and audited_names(members) == made, audited_names(members)
    audited = tsv(members, made[0])
    assert "score" not in audited.columns and audited.height < tsv(members, "C/T2_c_t2.tsv").height
    text = members["audit_steps.yaml"].decode()
    assert "drop low scores for p_plain" in text and "the score is not shown" in text
    assert audited["sample_id"].to_list() == home_table(world, nodes, "p_plain")["sample_id"].cast(pl.String).to_list()


def test_a_column_drop_for_one_plot_of_a_shared_named_t3_makes_the_steps_node_and_the_other_plot_keeps_its_table(tmp_path, monkeypatch):
    nodes = [drop("T3:p_steps_t3", column="score", reason="the score is not shown", for_plot="p_steps")]
    members, _ = export(tmp_path, monkeypatch, nodes, shared_t3=True)
    assert audited_names(members) == ["C/PS_audit_for_p_steps_audited.tsv"]
    assert "score" not in tsv(members, "C/PS_audit_for_p_steps_audited.tsv").columns
    assert "score" in tsv(members, "C/T3_p_steps_t3.tsv").columns



def test_a_column_drop_for_one_plot_of_the_column_that_plot_draws_is_refused_by_the_export_too(tmp_path, monkeypatch):
    """p_steps draws sample_id: the same rule as for all plots (D-0782 b). The export of a copy that holds such a drop refuses it."""
    nodes = [drop("T3:p_steps_t3", column="sample_id", reason="the id is not shown", for_plot="p_steps")]
    members, _ = export(tmp_path, monkeypatch, nodes, shared_t3=True, refused=True)
    said = members["EXPORT_NOT_CREATED.txt"].decode()
    assert "sample_id" in said and "p_steps" in said, said


def _export_recording_the_drawn_tables(root, monkeypatch, nodes, *, world=None, notes=None):
    """The real export, with the rows each plot is drawn from recorded: `(members, drawn)`, `drawn[plot_id]` the sorted `sample_id` of the table handed to the plot engine."""
    from app.shared.engines import PlotEngines

    world = world or world_of(root)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    drawn: dict = {}
    real_render = PlotEngines.render
    monkeypatch.setattr(PlotEngines, "render", lambda self, df, recipe, plot_id, **kw: (
        drawn.__setitem__(plot_id, sorted(df.collect()["sample_id"].to_list())), real_render(self, df, recipe, plot_id, **kw))[1])
    archive = zipfile.ZipFile(io.BytesIO(_run(_download_function(world, view, notes if notes is not None else [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes)))[0]))
    return {n.split("/", 1)[-1]: archive.read(n) for n in archive.namelist()}, drawn


def test_each_plot_of_the_export_is_drawn_from_the_table_of_the_place_it_reads_the_audited_one_when_a_step_reaches_it(tmp_path, monkeypatch):
    """The picture and the table file agree (D-1516, D-1614): with no step each plot is drawn from the table of its place (the file of that place); with an audit step at the named T3 of
    `p_steps` that plot is drawn from the audited table (the audited file) and `p_plain`, beside it, from the original. It was held by a per-plot T3 file test removed with the `from:`
    change. MUTATION P1: the export draws every plot from the original table of its place."""
    members, drawn = _export_recording_the_drawn_tables(tmp_path / "plain", monkeypatch, [])
    assert drawn["p_plain"] == sorted(tsv(members, "C/T2_c_t2.tsv")["sample_id"].to_list())
    assert drawn["p_steps"] == sorted(tsv(members, "C/T3_p_steps_t3.tsv")["sample_id"].to_list())
    members, drawn = _export_recording_the_drawn_tables(tmp_path / "audit", monkeypatch, [step("T3:p_steps_t3", op="ne", value=4, reason="s4 failed")])
    original, audited = tsv(members, "C/T3_p_steps_t3.tsv")["sample_id"].to_list(), tsv(members, "C/T3_p_steps_t3_audited.tsv")["sample_id"].to_list()
    assert "s4" in original and "s4" not in audited
    assert drawn["p_steps"] == sorted(audited) and "s4" not in drawn["p_steps"]
    assert drawn["p_plain"] == sorted(tsv(members, "C/T2_c_t2.tsv")["sample_id"].to_list()), "the plot beside the audited place keeps the original"


def test_a_plot_whose_named_t3_cannot_be_built_is_not_drawn_the_bundle_says_so_and_the_other_plot_is_exported(tmp_path, monkeypatch):
    """Nothing is lost silently: the named T3 drops a column that is not there; its table file is an `_ERROR.txt`, `p_steps` has no picture, a note names it, and `p_plain` is drawn and
    written. MUTATION F1: `_lost` in `export_handlers.py` keeps nothing (no note names the plot)."""
    world = Tier3World(tmp_path, tier2=(KEEP_FROM_2,), tier3=[{"action": "polars_drop", "columns": ["nope"]}])
    notes: list = []
    members, drawn = _export_recording_the_drawn_tables(tmp_path, monkeypatch, [], world=world, notes=notes)
    assert "C/T3_p_steps_t3_ERROR.txt" in members and "C/T3_p_steps_t3.tsv" not in members
    assert "p_steps" not in drawn and not any(n.endswith("plots/p_steps.png") for n in members)
    assert "p_plain" in drawn and any(n.endswith("plots/p_plain.png") for n in members)
    assert [m for kind, m in notes if kind in ("error", "warning") and "p_steps" in m], notes
