"""What a Try of a column drop says beyond "the column is gone": the notes of the gate and the MEASURED difference (D-0477, D-0927).

- `audit_run.changed_besides`: the words for two tables;
- the real trial (`PlaceTrial.try_step`) on a join whose two tables hold the same column name: the join below holds the other table's values after the drop, and the trial says so, place by place;
- the panel (`audit_try.panel_model`) shows the notes and the measured lines before the standing warning.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_drop_measured_at_try.py -q

# @deps
# provides: —
# consumes: app/modules/audit_run.py (changed_besides), app/modules/audit_trial.py (PlaceTrial), app/modules/audit_try.py (panel_model), libs/utils/src/utils/key_drop.py (DropGate.notes), app/tests/uncertain_drop_world.py
# consumed_by: —
# doc: .claude/knowledge/decision_ledger.md (D-0477, D-0927), .claude/design/spaces/HOME.md
# @end_deps
"""
import polars as pl
import pytest

from app.modules.audit_run import changed_besides
from app.modules.audit_trial import TRIAL_FOLDER, PlaceTrial
from app.modules.audit_try import DROP_WARNING, KIND_DROP, panel_model, tried_drop_nodes
from app.modules.audit_view import PlaceAudit
from app.tests.uncertain_drop_world import RID, World, tsv_frame
from utils.key_drop import DropGate
from utils.table_keys import clear_data_analysis_recipe_cache

BEFORE = pl.DataFrame({"a": [1, 2, 3], "b": ["x", None, "z"], "c": [1.0, float("nan"), 3.0]})


@pytest.mark.parametrize("after, same, words", [
    (BEFORE, True, ""),
    (BEFORE.drop("a"), False, ""),
    (BEFORE.drop("a").select("c", "b"), False, ""),                                                     # the order of the columns is not a change of the data
    (BEFORE.drop("a").head(2), False, "3 rows before, 2 rows after"),
    (BEFORE.drop("a", "b"), False, "columns that are also gone: b"),
    (BEFORE.drop("a").with_columns(d=pl.lit(1)), False, "new columns: d"),
    (BEFORE.drop("a").reverse(), False, "other values in: b, c"),                                       # the order of the rows is
    (BEFORE.with_columns(a=pl.lit(9, pl.Int64)), False, "other values in: a"),                          # the name is still there and holds something else
])
def test_what_differs_besides_the_dropped_column_is_said_in_words(after, same, words):
    assert changed_besides(BEFORE.lazy(), after.lazy(), ["a"]) == (same, words)


@pytest.fixture(scope="module")
def world(tmp_path_factory):
    """A and B both have `x`; J joins B to A, so it holds A's `x` and B's as `x_right`. Nothing reads either; the plot draws `g`."""
    tables = {"A": tsv_frame(sample_id=["s1", "s2"], x=["A1", "A2"], g=["g1", "g2"], free=["f1", "f2"]), "B": tsv_frame(sample_id=["s1", "s2"], x=["B1", "B2"])}
    join = {"action": "polars_join", "right_ingredient": "B", "on": ["sample_id"], "how": "left", "maintain_order": "left_right"}
    plot = {"target_dataset": "J", "mapping": {"x": "g"}, "layers": [{"name": "plotnine_geom_bar", "params": {}}]}
    yield World(tmp_path_factory.mktemp("measured"), tables, {"A": {}, "B": {}}, {"J": {"from": ["A", "B"], "ui_label": "J", "tier1": {"steps": [join]}}}, {"P": plot})
    clear_data_analysis_recipe_cache()


def tried(world, tmp_path, column):
    trial = PlaceTrial(world.orch, PlaceAudit(world.orch, tmp_path / "anchors", tmp_path / "audit_anchors"), tmp_path / TRIAL_FOLDER)
    (tmp_path / "anchors").mkdir()
    result = trial.try_step(RID, [], tried_drop_nodes([column], ["T1:A"]), world.plans)
    trial.discard()
    assert result.error is None, result.error
    return result


def test_the_trial_measures_at_every_table_it_reaches_what_changed_besides_the_column(world, tmp_path):
    reached = {r.node: r for r in tried(world, tmp_path, "x").reaches}
    assert set(reached) == {"T1:J", "P:P"}
    for item in reached.values():
        assert item.besides == "columns that are also gone: x_right; other values in: x" and item.state == "table changed"
    notes = DropGate(world.original.raw, world.plans).notes("T1:A", ["x"])
    assert len(notes) == 1 and "'x_right'" in notes[0] and "No later step and no plot uses it." in notes[0], "the gate knew it before the trial"


def test_a_drop_that_takes_only_its_column_says_nothing_more(world, tmp_path):
    result = tried(world, tmp_path, "free")
    assert result.reaches and all(r.besides == "" and r.state == "table changed" for r in result.reaches)
    assert DropGate(world.original.raw, world.plans).notes("T1:A", ["free"]) == ()
    assert panel_model(result, [], lambda n: n, KIND_DROP).warnings == (DROP_WARNING,)


def test_the_panel_says_the_notes_then_what_was_measured_then_the_standing_warning(world, tmp_path):
    result = tried(world, tmp_path, "x")
    shown = panel_model(result, [], lambda n: f"name of {n}", KIND_DROP, notes=("a note of the gate",)).warnings
    assert shown[0] == "a note of the gate" and shown[-1] == DROP_WARNING
    assert "At name of T1:J more than the column changed (columns that are also gone: x_right; other values in: x). Check it before you add the step." in shown
    assert panel_model(result, [], lambda n: n, "filter", notes=("a note of the gate",)).warnings == (), "a condition has no line of a drop"
