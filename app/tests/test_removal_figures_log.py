"""Item 577: what a step takes away from a figure is kept in the audit log: at the add (this step), at the removal and at a metadata update (the steps still in force against the original recipe).

# @deps
# consumes: app/modules/audit_trial.py (figures_between), app/modules/removal_facts.py (figure_records), app/modules/audit_log.py, app/modules/audit_log_use.py, app/tests/test_audit_view.py (World)
# @end_deps
"""
from app.modules import audit_log as L
from app.modules.audit_log_use import record_added, record_removed
from app.modules.steps_effect import figures_between
from app.modules.removal_facts import FigureFacts, figure_records
from app.tests.test_audit_view import RECIPE_ID, World
from app.tests.live_session import live_session
from utils.entity_words import entity_words

PLACE = "T1:PlasmidFinder_with_metadata"
FIGURE = "plasmid_by_country"


def _name(node):
    return "Plasmid Prevalence by Country"


def _step(world, value, na="remove", column="plasmid_name", op="eq"):
    return world.node(place=PLACE, params={"column": column, "op": op, "value": value, "na": na, "dtype": "String"})


def _between(world, tmp_path, applied, tried):
    facts, why = figures_between(world.orch, world.anchors, tmp_path / "audit_trial", RECIPE_ID, applied, tried, world.plans)
    assert why == "" and facts is not None, why
    return {f.plot: f for f in facts}


def test_an_added_step_and_the_steps_in_force_are_two_different_counts_and_a_removal_leaves_the_other_one(tmp_path):
    world = World(tmp_path)
    table = world.original_place(PLACE).collect()
    ids = lambda name: set(table.filter(table["plasmid_name"] == name)["sample_id"].to_list())
    every = set(table["sample_id"].drop_nulls().to_list())
    assert ids("IncX1"), "the demo must hold the plasmid"
    one = sorted(ids("IncX1"))[0]
    first, second = _step(world, "IncX1"), _step(world, one, column="sample_id", op="ne")
    alone = _between(world, tmp_path, [], [first])[FIGURE]
    assert set(alone.gone) == every - ids("IncX1")
    both = _between(world, tmp_path, [], [first, second])[FIGURE]
    on_top = _between(world, tmp_path, [first], [second])[FIGURE]
    assert (both.before, on_top.before) == (len(every), alone.after), "the add counts from the steps before it, the steps in force from the original"
    assert set(both.gone) == set(alone.gone) | set(on_top.gone)
    assert set(_between(world, tmp_path, [], [second])[FIGURE].gone) == {one}, "with the first step taken out, only the second one's sample is lost"
    assert not [p for p in (tmp_path / "audit_trial").glob("*") if p.is_dir()], "a computation leaves no folder behind"


def test_a_column_drop_takes_no_line_and_a_step_that_cannot_run_is_told_and_not_a_number(tmp_path):
    world = World(tmp_path)
    drop = world.node(place=PLACE, node_type="drop_column", params={"column": "plasmid_name"})
    assert figures_between(world.orch, world.anchors, tmp_path / "audit_trial", RECIPE_ID, [], [drop], world.plans) == ((), "")
    facts, why = figures_between(world.orch, world.anchors, tmp_path / "audit_trial", RECIPE_ID, [], [_step(world, "x", column="no_such_column")], world.plans)
    assert facts is None and why


FACTS = (FigureFacts(FIGURE, "sample_id", before=42, after=40, gone=("S1", "S2"), fewer=("S3",)), FigureFacts("other", why="no_id"))


def _log_of(tmp_path, steps):
    state = {"session_id": live_session(tmp_path, "s_20261201T090000_abcdef")}
    records = figure_records(FACTS, _name, entity_words({}).short())
    assert record_added(tmp_path, state, "r", steps, what_words=lambda n: "plasmid", place_words="T1", initials="AB", figures=records).written
    log = L.AuditLog(L.log_path(tmp_path / "SPARMVET-VIZ_APP" / "logs" / "audit_logs", state["session_id"]))
    return state, log


def test_the_log_keeps_every_id_once_and_the_readable_text_says_each_figure(tmp_path):
    from app.tests.test_audit_log import _node
    steps = [_node("T1:ResFinder", "d1"), _node("T2:ResFinder", "d1")]
    state, log = _log_of(tmp_path, steps)
    added = [r for r in log.read() if r["event"] == L.EVENT_ADDED]
    assert "figures" not in added[0] and added[1]["figures"][0]["gone"] == ["S1", "S2"], "told once, with the last line"
    view = L.render_view(log.read())
    assert 'Figure "Plasmid Prevalence by Country": entities 42 before, 40 after.' in view
    assert "No longer counted (2): S1, S2" in view and "With lines removed (1): S3" in view
    assert "the app cannot tell how many entities it still counts" in view


def test_after_a_removal_the_last_line_says_what_is_true_and_nothing_lost_is_said_as_nothing(tmp_path):
    from app.tests.test_audit_log import _node
    state, log = _log_of(tmp_path, [_node("T1:ResFinder", "d1")])
    node = _node("T1:ResFinder", "d1")
    for figures, expected in (([], "Figures now, with the steps still in force, against the original recipe: none loses anything by the audit steps."),
                              ({"not_computed": "no table"}, "Figures now, with the steps still in force, against the original recipe: not computed (no table).")):
        assert record_removed(tmp_path, state, "r", [node], place_words=lambda n: "T1", initials="AB", now_in_force=[], figures_now=figures).written
        assert expected in L.render_view(log.read())


def test_a_step_that_takes_nothing_from_a_figure_says_nothing_about_figures(tmp_path):
    from app.tests.test_audit_log import _node
    state = {"session_id": live_session(tmp_path, "s_20261201T090000_abcdef")}
    assert record_added(tmp_path, state, "r", [_node()], what_words=lambda n: "x", place_words="T1", initials="AB", figures=[]).written
    log = L.AuditLog(L.log_path(tmp_path / "SPARMVET-VIZ_APP" / "logs" / "audit_logs", state["session_id"]))
    assert "Figures (" not in L.render_view(log.read())


def test_the_figure_ids_in_the_readable_text_are_cut_with_the_record_named(tmp_path):
    ids = [f"S{i}" for i in range(L.ID_DISPLAY + 3)]
    lines = L._figure_lines([{"name": "F", "entity": "samples", "before": len(ids), "after": 0, "gone": ids, "fewer": []}], 7, now=False)
    assert lines[-1].endswith(f"and 3 more: see audit_log.jsonl, record 7") and "With lines removed" not in "".join(lines)
