"""What a Try of a column drop says beyond "the column is gone": the notes of the gate and the MEASURED difference (D-0477, D-0927).

- `audit_run.changed_besides`: the words for two tables;
- the real trial (`PlaceTrial.try_step`) on a join whose two tables hold the same column name: the join below holds the other table's values after the drop, and the trial says so, place by place;
- a later step with a formula, which the app does not read (D-0356): a drop that breaks it and one that changes its result, from the warning to what the user sees and can add;
- the panel (`audit_try.panel_model`) shows the notes, the measured lines and the line that says the tables were compared.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_drop_measured_at_try.py -q

# @deps
# provides: —
# consumes: app/modules/audit_run.py (changed_besides), app/modules/audit_trial.py (PlaceTrial), app/modules/audit_try.py (panel_model), libs/utils/src/utils/key_drop.py (DropGate.notes, DropGate.formula_steps, drop_warning), app/tests/uncertain_drop_world.py
# consumed_by: —
# doc: .claude/knowledge/decision_ledger.md (D-0477, D-0927), .claude/design/spaces/HOME.md
# @end_deps
"""
import polars as pl
import pytest

from app.modules.audit_run import changed_besides
from app.modules.audit_trial import PlaceTrial, TrialRefused
from app.modules.steps_effect import TRIAL_FOLDER
from app.modules.audit_try import DROP_COMPARED, KIND_DROP, panel_model, tried_drop_nodes
from app.modules.audit_view import PlaceAudit
from app.tests.uncertain_drop_world import RID, World, tsv_frame
from utils.key_drop import DropGate, drop_warning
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
    assert panel_model(result, [], lambda n: n, KIND_DROP).warnings == (DROP_COMPARED,)


def test_the_panel_says_the_notes_then_what_was_measured_then_that_the_tables_were_compared(world, tmp_path):
    result = tried(world, tmp_path, "x")
    shown = panel_model(result, [], lambda n: f"name of {n}", KIND_DROP, notes=("a note of the gate",)).warnings
    assert shown[0] == "a note of the gate" and shown[-1] == DROP_COMPARED
    assert "At name of T1:J more than the column changed (columns that are also gone: x_right; other values in: x). Check it before you add the step." in shown
    from app.modules.audit_try import NO_ROW_REMOVED
    expected = tuple(f"{e.place}: {NO_ROW_REMOVED}" for e in result.effects if e.rows_removed == 0)
    assert expected, "the fixture must hold a place that removes no row, or this check proves nothing"
    # a condition has no line of a drop: only the line of D-0845, exactly one for each place that removes no row
    assert panel_model(result, [], lambda n: n, "filter", notes=("a note of the gate",)).warnings == expected


# ---------------------------------------------------------------------------------------------------------------- a later step with a formula (D-0356, D-0444, D-0927)

@pytest.fixture(scope="module")
def formulas(tmp_path_factory):
    """`share` names `a` inside its formula; `total` takes every number column without naming one. The app reads neither formula; nothing else needs `a`, `n` or `m`."""
    numbers = tsv_frame(sample_id=["s1", "s2"], a=["1", "2"], n=[10, 20], m=[1, 2], g=["g1", "g2"])
    steps = [{"action": "polars_with_columns", "named_exprs": {"share": "pl.col('a').cast(pl.Int64) * 2"}}, {"action": "polars_with_columns", "named_exprs": {"total": "pl.sum_horizontal(pl.col(pl.Int64))"}}]
    plot = {"target_dataset": "T", "mapping": {"x": "g"}, "layers": [{"name": "plotnine_geom_bar", "params": {}}]}
    yield World(tmp_path_factory.mktemp("formulas"), {"T": numbers}, {"T": {"tier1": [], "tier2": steps}}, {}, {"P": plot})
    clear_data_analysis_recipe_cache()


def try_at(world, tmp_path, column, place="T1:T"):
    """The gate's answer, then the trial with the gate's warning, as the handler gives them to the panel."""
    (tmp_path / "anchors").mkdir()
    gate, nodes = DropGate(world.original.raw, world.plans), tried_drop_nodes([column], [place])
    assert gate.plain_refusal(place, [column]) is None, "a drop that only a formula may read is accepted"
    warning = drop_warning(gate.formula_steps(place, [column]))
    trial = PlaceTrial(world.orch, PlaceAudit(world.orch, tmp_path / "anchors", tmp_path / "audit_anchors"), tmp_path / TRIAL_FOLDER)
    result = trial.try_step(RID, [], nodes, world.plans)
    return trial, nodes, result, panel_model(result, [], lambda n: n, KIND_DROP, notes=(warning,)), warning


def test_a_drop_that_breaks_a_formula_is_warned_of_then_fails_at_try_with_the_step_and_the_column_and_cannot_be_added(formulas, tmp_path):
    """MUTATION: the panel of a failed trial shows no warning."""
    trial, nodes, result, shown, warning = try_at(formulas, tmp_path, "a")
    assert "'polars_with_columns' (" in warning and "the result can change or a step can fail" in warning.lower()
    assert result.error and "polars_with_columns" in result.error and '"a"' in result.error and "\n" not in result.error and "Resolved plan" not in result.error, result.error
    assert shown.error == f"This step cannot be tried: {result.error}" and shown.warnings == (warning,) and shown.effects == ()
    with pytest.raises(TrialRefused):
        trial.apply_trial(RID, [], nodes, "a reason", formulas.plans)
    assert not list((tmp_path / "audit_anchors").rglob("*.parquet")), "no table of the broken step is kept"


def test_a_drop_that_changes_the_result_of_a_formula_without_an_error_is_warned_of_and_the_change_is_shown_at_the_table(formulas, tmp_path):
    trial, nodes, result, shown, warning = try_at(formulas, tmp_path, "n")
    assert result.error is None and "'polars_with_columns' (" in warning
    changed = {r.node: r.besides for r in result.reaches if r.besides}
    assert changed and set(changed.values()) == {"other values in: total"}, changed
    assert shown.warnings[0] == warning and shown.warnings[-1] == DROP_COMPARED
    assert [w for w in shown.warnings if "more than the column changed (other values in: total)" in w]
