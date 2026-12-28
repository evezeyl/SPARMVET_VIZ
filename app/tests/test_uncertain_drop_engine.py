"""A drop the walk cannot follow to the end is REFUSED, red and not tickable (D-0460; it replaces D-0449, which allowed it with a warning). These tests keep what the real engine
says about each such drop, as facts, so that the owner can decide later which steps the app learns to follow (the catalogue she ordered): the drop is written as a step of the recipe's
own author (`World.drop_built`, the only way to ask the engine, since the gate no longer writes it as an audit step), and the engine's tables are compared with the recipe's own.
Her condition stays (D-0450, "do not get wrong results because we did not select the correct scope"): the refusal is the answer; these tests record what would have happened.

Every case is a small recipe written to disk by `uncertain_drop_world.World` (no shipped recipe changes, D-0373) and built by the app's own `materialize_tier1/2/3`. Each case is classified:

  INTENDED   the table the user meant: the column is gone where it was dropped, every other column holds the same values;
  PLAIN      the build stops with an error that names the column and the step that needs it;
  MESSAGE    a different table than the one before, which the refusal sentence names before anything is written (a same-named column of a join);
  SILENT     a different table with no error: a formula that takes every column. The gate does not read a formula (D-0356), so it accepts the drop with a warning that names the step
             (D-0927), and the trial shows what changed.

| case                                                                    | place        | uncertain | what the engine does with the drop       | the drop           |
|-------------------------------------------------------------------------|--------------|-----------|------------------------------------------|--------------------|
| a  drop after an unpivot (the column is no longer a column there)       | T1:T         | no        | PLAIN ("a" not found)                    | written, plain run |
| b  drop before an unpivot that names the column                          | T1:T         | yes       | PLAIN                                    | refused            |
| b2 drop before an unpivot that does not name it (it vanishes there)       | T1:T         | yes       | INTENDED (no table after it changes)     | refused            |
| c1 reshape back to wide, the column is back, drop it                      | T2:T         | no        | INTENDED                                 | written            |
| c2 the same column dropped before the reshape back                        | T1:T         | no        | PLAIN                                    | written, plain run |
| c4 drop before an unpivot, a pivot after it (plot's own steps)            | T1:T         | yes       | PLAIN                                    | refused            |
| d  a later formula, select, join on the column                            | T1:T         | no / yes  | PLAIN (the join: refused with the plan)  | formula: written with the warning; select, join: refused |
| e  the steps the walk does not read (unpivot, str_split, explode, fill, describe, pivot) | T1:T | yes | PLAIN or INTENDED, per step              | refused            |
| f  the shipped recipes: 11 places only blind, 17 uncertain with the plan  | T1:*         | yes       | refused with the plan / 8 INTENDED / 9 PLAIN | refused        |
| h  a same-named column of a join that changes meaning                    | T1:T         | yes       | MESSAGE (the refusal names it)           | refused            |
| i  a formula that takes every column (pl.all())                          | T1:T         | yes / no  | SILENT                                   | refused / written with the warning |
| g  every INTENDED case: the other columns hold the same values            |              |           | asserted in each                         |                    |

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_uncertain_drop_engine.py -q
"""
import json
from pathlib import Path

import polars as pl
import re

import pytest

from app.modules.audit_run import AuditRunError, run_audit
from app.modules.orchestrator import DataOrchestrator
from app.shared.plan_composer import compose_plan_book
from utils.place_names import place_name
from utils.recipe_graph import build_graph
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe, loaded_from_resolved
from app.tests.uncertain_drop_world import World, author_version, build_all, changed_tables, lost_and_rest, step_drop, tsv_frame, with_author_step
from utils import key_drop
from utils.lineage_records import PLOT_USES_COLUMN
from utils.audit_copy import AuditCopyError, AuditStep, add_step, remove_step, start_audit, with_audit_steps

T = tsv_frame(sample_id=["s1", "s2", "s3"], a=["a1", "a2", "a3"], b=["b1", "b2", "b3"], c=["c1", "c2", "c3"])
B = tsv_frame(sample_id=["s1", "s2", "s3"], lab=["X", "Y", "Z"])


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def unpivot(on, index):
    return {"action": "polars_unpivot", "on": list(on), "index": list(index), "variable_name": "variable", "value_name": "value"}


def pivot(index):
    return {"action": "polars_pivot", "on": ["variable"], "index": list(index), "values": ["value"], "aggregate_function": "first"}


def join_step(right, on="sample_id"):
    return {"action": "polars_join", "right_ingredient": right, "on": [on], "how": "left", "maintain_order": "left_right"}


def with_columns(**formulas):
    return {"action": "polars_with_columns", "named_exprs": dict(formulas)}


def plot(target, x="sample_id", tier3=None):
    return {"target_dataset": target, "mapping": {"x": x}, "layers": [{"name": "plotnine_geom_bar", "params": {}}], **({"tier3": {"steps": list(tier3)}} if tier3 else {})}


def join_of(*tables, steps=()):
    return {"from": list(tables), "tier1": {"steps": list(steps)}}


ROOT = Path(__file__).resolve().parents[2]
DEMO = "1_test_data_ST22_dummy"


def shipped(recipe_id):
    """A shipped recipe with the engine's plan of it, read only: (orchestrator, loaded recipe, graph, plan book)."""
    orch = DataOrchestrator(ROOT / "testing" / "recipes")
    loaded = load_data_analysis_recipe(ROOT / "testing" / "recipes" / f"{recipe_id}.yaml")
    graph = build_graph(loaded.raw)
    return orch, loaded, graph, compose_plan_book(orch, recipe_id, loaded, graph)


HEAD = {"action": "polars_head", "n": 1000}   # a harmless step: it gives a plot a named T3 of its own to write at


def world(tmp_path, tables, schemas, joins=None, plots=None):
    return World(tmp_path, tables, schemas, joins, plots)


def assert_plain(error: AuditRunError, column: str):
    """The sentence a person reads: one line, the audit step, the column, no plan of the engine."""
    text = str(error)
    assert text.startswith("The audit step audit_1a2b3c4d_1 at ") and column in text, text
    assert "\n" not in text and "Resolved plan" not in text and "Traceback" not in text and "polars.exceptions" not in text, text


def run_error(w, audit) -> AuditRunError:
    with pytest.raises(AuditRunError) as raised:
        w.run(audit)
    return raised.value


def refusal(w, place: str, column: str, *, blind: bool = False) -> str:
    """The sentence the gate gives for the drop, through the way every caller writes a step (`add_step`): the red line, nothing written. With and without the engine's plan the text holds the
    capital YET, and the copy stays as it was."""
    audit = start_audit(w.original.raw, "1a2b3c4d")
    with pytest.raises(AuditCopyError) as raised:
        add_step(audit, place, step_drop(column), "because", plans=None if blind else w.plans)
    text = str(raised.value)
    assert text.startswith(f"The app cannot YET follow the column {column!r} at {place.replace(":", ": ")} to the end"), text
    assert "the drop is not written" in text and "may fail" not in text and "Warning" not in text
    assert audit.created == 0 and audit.recipe == w.original.raw, "a refused call changes nothing"
    assert w.hand_made_audit(place, step_drop(column)).created == 1
    return text


def the_run_refuses_a_hand_made_drop(w, place: str, column: str) -> str:
    """What `run_audit` says to a drop that a file or an old session holds past the gate: the same refusal, before anything is built."""
    error = str(run_error(w, w.hand_made_audit(place, step_drop(column))))
    assert "cannot YET follow" in error and "\n" not in error and "Resolved plan" not in error, error
    return error


# ------------------------------------------------------------------------------------------------------------------- a and b: the place of the drop against the unpivot

def test_a_drop_after_an_unpivot_names_a_column_that_is_no_longer_there_and_ends_as_a_plain_error(tmp_path):
    """Case a. After the unpivot `a` is a value of `variable`, not a column: the facts are empty (nothing to follow), the drop is written, the build says so."""
    w = world(tmp_path, {"T": T, "B": B}, {"T": {"tier1": [unpivot(["a", "b"], ["sample_id", "c"])]}, "B": {}}, {}, {"Q": plot("T")})
    facts = w.facts("T1:T", "a")
    assert not facts.refused and not facts.uncertain and not facts.needs
    assert w.original_built().tables["T1:T"].columns == ["sample_id", "c", "variable", "value"]
    audit = w.copy_with("T1:T", step_drop("a"))
    assert w.audit_built(audit).error and '"a" not found' in w.audit_built(audit).error
    error = run_error(w, audit)
    assert_plain(error, '"a" not found') and "T1:T" in str(error) and "polars_drop" in str(error)


def test_the_error_of_a_failed_audit_step_is_one_line_without_the_engines_plan_while_the_engine_itself_prints_its_plan(tmp_path):
    """Review point 3 of 2026-11-21, a direct test with the real engine: an audit step written at the last place before a plot, its named T3 (where HOME writes a drop) that names a column the plot's table does not have fails
    when the plot's table is collected, and the engine's own text then holds its plan on several lines. The error the run gives (`short_engine_text` in `audit_run`) is the step, the
    place and the column, in one line. MUTATION AR1 (the run puts `str(error)` back) fails here."""
    w = world(tmp_path, {"T": T, "B": B}, {"T": {"tier1": []}, "B": {}}, {}, {"Q": plot("T", tier3=[HEAD])})
    assert w.facts("T3:Q_t3", "nope") is not None and not w.facts("T3:Q_t3", "nope").uncertain, "the last place before a figure is never refused: the engine says the column is missing"
    audit = w.copy_with("T3:Q_t3", step_drop("nope"))
    with pytest.raises(pl.exceptions.ColumnNotFoundError) as of_the_engine:
        pl.LazyFrame({"a": [1]}).drop("nope").collect()
    engine_text = str(of_the_engine.value)
    assert "Resolved plan" in engine_text and "\n" in engine_text, "the premise: the engine's own text carries its plan"
    text = str(run_error(w, audit))
    assert text.startswith("The audit step audit_1a2b3c4d_1 at T3: Q_t3 (of T) cannot be applied: ") and '"nope"' in text
    assert "Resolved plan" not in text and "\n" not in text and len(text) < 600, text


def test_a_drop_before_an_unpivot_that_names_the_column_is_refused_and_the_engine_would_have_stopped_with_a_plain_error(tmp_path):
    """Case b: the unpivot is in tier 2 and names `a`; the drop (end of tier 1) is before it. The walk cannot read the unpivot: the drop is refused, the sentence says where it lost the
    column; had it been written, the build would have said which step needs it."""
    w = world(tmp_path, {"T": T, "B": B}, {"T": {"tier1": [], "tier2": [unpivot(["a", "b"], ["sample_id", "c"])]}, "B": {}}, {}, {"Q": plot("T")})
    facts = w.facts("T1:T", "a")
    assert facts.uncertain and [(r.code, r.get("action")) for r in facts.unfollowed] == [("step_not_read", "polars_unpivot")]
    said = key_drop.key_drop_problem(w.original.raw, "T1:T", ["a"], w.plans)
    assert "it reaches step 1 of T2: T_t2 (of T) (polars_unpivot), a step the app cannot read" in said and "'a'" in said
    assert refusal(w, "T1:T", "a") == said
    the_run_refuses_a_hand_made_drop(w, "T1:T", "a")
    built = w.drop_built("T1:T", "a")
    assert built.error and '"a" not found' in built.error


def test_a_drop_before_an_unpivot_that_does_not_name_the_column_is_refused_and_the_engine_would_have_given_the_intended_table(tmp_path):
    """Case b2: `a` is neither in `on` nor in `index`, so the unpivot drops it anyway. The drop is uncertain for the walk and harmless for the data: the table of tier 1 loses `a`, every
    table after the unpivot is the same as before, no plot changes, no other column changes (case g). The app still cannot say so, so the line is red: it is the price of not guessing."""
    w = world(tmp_path, {"T": T, "B": B}, {"T": {"tier1": [], "tier2": [unpivot(["b"], ["sample_id", "c"])]}, "B": {}}, {}, {"Q": plot("T")})
    assert w.facts("T1:T", "a").uncertain
    refusal(w, "T1:T", "a")
    before, after = w.original_built(), w.drop_built("T1:T", "a")
    assert not before.error and not after.error
    assert lost_and_rest(before.tables["T1:T"], after.tables["T1:T"]) == ({"a"}, set(), True)
    assert changed_tables(before, after) == {"T1:T"}, "no table after the unpivot, no plot, no other table changes"


# ------------------------------------------------------------------------------------------------------------------- c: reshape back to wide

def wide_world(tmp_path, tier2=(), tier3=()):
    return world(tmp_path, {"T": T, "B": B}, {"T": {"tier1": [unpivot(["a", "b"], ["sample_id", "c"])], "tier2": list(tier2)}, "B": {}}, {}, {"Q": plot("T", tier3=tier3)})


def test_after_a_reshape_back_to_wide_the_column_is_a_column_again_and_its_drop_is_the_intended_table(tmp_path):
    """Case c1: the unpivot is in tier 1, the pivot in tier 2: `a` is back at the end of tier 2. The drop there is certain (nothing is built after it), allowed, and gives the wide
    table without `a`; the long table of tier 1 and every other column are unchanged."""
    w = wide_world(tmp_path, tier2=[pivot(["sample_id", "c"])])
    before = w.original_built()
    assert before.tables["T2:T_t2"].columns == ["sample_id", "c", "a", "b"]
    assert not w.facts("T2:T_t2", "a").uncertain and key_drop.key_drop_problem(w.original.raw, "T2:T_t2", ["a"], w.plans) is None
    audit = w.copy_with("T2:T_t2", step_drop("a"))
    after = w.audit_built(audit)
    assert not after.error
    assert lost_and_rest(before.tables["T2:T_t2"], after.tables["T2:T_t2"]) == ({"a"}, set(), True)
    assert lost_and_rest(before.tables["P:Q"], after.tables["P:Q"]) == ({"a"}, set(), True)
    assert before.tables["T1:T"].equals(after.tables["T1:T"])
    assert w.run(audit).affected_plots == ["Q"]


def test_the_same_column_dropped_before_the_reshape_is_not_a_column_there_and_ends_as_a_plain_error(tmp_path):
    """Case c2: the name `a` comes back only after the pivot; at the end of tier 1 it is a value, so the drop names something that is not there: plain error, no table."""
    w = wide_world(tmp_path, tier2=[pivot(["sample_id", "c"])])
    assert not w.facts("T1:T", "a").uncertain
    error = run_error(w, w.copy_with("T1:T", step_drop("a")))
    assert_plain(error, '"a" not found') and "tier 1 of the table 'T'" in str(error)


def test_a_drop_before_an_unpivot_that_a_pivot_in_the_plots_own_steps_undoes_is_refused_and_the_engine_would_stop_with_a_plain_error(tmp_path):
    """Case c4: unpivot in tier 2, pivot in the plot's tier 3: the plot would show `a` as a column again, but the unpivot needs it first: the build stops at the unpivot."""
    w = world(tmp_path, {"T": T, "B": B}, {"T": {"tier1": [], "tier2": [unpivot(["a", "b"], ["sample_id", "c"])]}, "B": {}}, {}, {"Q": plot("T", tier3=[pivot(["sample_id", "c"])])})
    assert w.original_built().tables["P:Q"].columns == ["sample_id", "c", "a", "b"]
    assert w.facts("T1:T", "a").uncertain
    refusal(w, "T1:T", "a")
    built = w.drop_built("T1:T", "a")
    assert built.error and '"a" not found' in built.error


# ------------------------------------------------------------------------------------------------------------------- d: a later step needs the column

def test_a_later_formula_or_select_that_needs_the_dropped_column_ends_as_a_plain_error(tmp_path):
    for later, shown in (({"action": "polars_with_columns", "named_exprs": {"z": "pl.col('a') + pl.col('b')"}}, '"a"'),
                         ({"action": "polars_select", "exprs": ["sample_id", "a"]}, '"a"')):
        w = world(tmp_path / later["action"], {"T": T, "B": B}, {"T": {"tier1": [], "tier2": [later]}, "B": {}}, {}, {"P": plot("T")})
        if later["action"] == "polars_select":
            with pytest.raises(AuditCopyError, match="A column that a later step or a plot reads cannot be dropped through the audit") as refused:
                w.copy_with("T1:T", step_drop("a"))        # the decided rule (D-0782 b, D-0927): a step that names the column makes the gate refuse the drop
            assert later["action"] in str(refused.value)
        else:
            w.copy_with("T1:T", step_drop("a"))            # a formula is not read by the gate (D-0356): the warning names its step, and the run is the net
            assert len(key_drop.DropGate(w.original.raw, w.plans).formula_steps("T1:T", ["a"])) == 1
        error = run_error(w, w.hand_made_audit("T1:T", step_drop("a")))      # a hand-made copy past the gate: the run itself refuses or ends as a plain error
        if later["action"] == "polars_select":
            assert "A column that a later step or a plot reads cannot be dropped through the audit" in str(error) and "\n" not in str(error)
        else:
            assert_plain(error, shown)
            assert later["action"] in str(error)
        stopped = w.drop_built("T1:T", "a").error                             # and the engine would have stopped, with a plain error
        assert stopped and shown in stopped and "T2: T_t2" in stopped and "Resolved plan" not in stopped, stopped


def join_world(tmp_path, left_steps, key="k"):
    left = tsv_frame(sample_id=["s1", "s2", "s3"], k=["k1", "k2", "k3"], a=["a1", "a2", "a3"])
    right = tsv_frame(k=["k1", "k2", "k3"], lab=["X", "Y", "Z"])
    return world(tmp_path, {"T": left, "B": right}, {"T": {"tier1": list(left_steps)}, "B": {}}, {"J": join_of("T", "B", steps=[join_step("B", key)])}, {"P": plot("J")})


FILL = {"action": "polars_fill_null", "columns": ["a"], "value": "zz"}


def test_a_join_key_behind_a_step_the_walk_cannot_read_is_refused_as_a_key_with_the_plan_and_as_not_followed_blind_and_the_run_refuses_a_hand_made_one(tmp_path):
    """Case d, the join: the key `k` of the join in J, the table T has a step the walk does not read before it (a fill). With the engine's plan: refused, by the join that needs it.
    Blind (no engine): the walk cannot follow, so the drop is refused as not followed (D-0460); a copy that holds it past the gate is refused by the run, which composes the plan
    itself: before anything is built, by the join that reads the key."""
    w = join_world(tmp_path, [FILL])
    assert w.facts("T1:T", "k").refused
    with pytest.raises(AuditCopyError, match="read as a join key by step 1 of T1: J"):
        w.copy_with("T1:T", step_drop("k"))
    blind = key_drop.DropGate(w.original.raw).facts("T1:T", "k")
    assert blind.uncertain and not blind.refused
    refusal(w, "T1:T", "k", blind=True)
    error = run_error(w, w.hand_made_audit("T1:T", step_drop("k")))
    assert "read as a join key by step 1 of T1: J" in str(error) and "Resolved plan" not in str(error) and "\n" not in str(error)
    assert not (w.root / "run_audit").exists() or list((w.root / "run_audit").glob("*.parquet")) == [], "nothing was built"


def test_a_drop_of_a_column_a_join_does_not_read_keeps_the_joined_table_and_changes_nothing_else(tmp_path):
    w = join_world(tmp_path, [FILL])
    before = w.original_built()
    audit = w.copy_with("T1:T", step_drop("a"))
    after = w.audit_built(audit)
    assert not after.error
    for table in ("T1:T", "T1:J", "P:P"):
        assert lost_and_rest(before.tables[table], after.tables[table]) == ({"a"}, set(), True), table


# ------------------------------------------------------------------------------------------------------------------- e: the steps the walk does not read

NUMBERS = tsv_frame(sample_id=["s1", "s2", "s3"], q1=[1, 2, 3], q2=[10, 20, 30], q3=[100, 200, 300])


@pytest.mark.parametrize("name, tier1, tier2, dropped, needs_it, unsure", [
    ("unpivot", [], [unpivot(["a", "b"], ["sample_id", "c"])], "a", True, True),
    ("unpivot_index", [], [unpivot(["b"], ["sample_id", "c"])], "c", True, False),
    ("str_split", [], [{"action": "polars_str_split", "columns": ["a"], "by": "1"}], "a", True, False),
    ("explode", [{"action": "polars_str_split", "columns": ["a"], "by": "1"}], [{"action": "polars_explode", "columns": ["a"]}], "a", True, False),
    ("fill_null", [], [{"action": "polars_fill_null", "columns": ["a"], "value": "zz"}], "a", True, False),
    ("fill_null_other", [], [{"action": "polars_fill_null", "columns": ["a"], "value": "zz"}], "b", False, False),
])
def test_the_steps_after_a_drop_end_as_a_plain_error_where_they_need_the_column_and_as_the_intended_table_where_they_do_not_and_the_unread_one_is_refused(
        tmp_path, name, tier1, tier2, dropped, needs_it, unsure):
    """Case e. A step after the drop that NAMES the dropped column stops the build, named; one that does not name it passes the drop through: the column gone, the rest holds. Of these
    steps only the unpivot is one the walk does not follow for the column: its drop is refused (the engine's answer is kept through `drop_built`); the others are followed (the column is
    found through them), a drop of a column that a later step names is refused (the decided rule, D-0782 b); a drop of another column is written and passes through."""
    w = world(tmp_path, {"T": T, "B": B}, {"T": {"tier1": tier1, "tier2": tier2}, "B": {}}, {}, {"Q": plot("T")})
    assert w.facts("T1:T", dropped).uncertain is unsure
    before = w.original_built()
    if unsure:
        refusal(w, "T1:T", dropped)
        after = w.drop_built("T1:T", dropped)
    elif needs_it:
        # the decided rule (D-0782 b, D-0927): a step after the drop that names the column makes the gate refuse the drop, at Try and in the run of a hand-made copy; the engine's answer is kept as a fact
        with pytest.raises(AuditCopyError, match="A column that a later step or a plot reads cannot be dropped through the audit") as refused:
            w.copy_with("T1:T", step_drop(dropped))
        assert "names " + repr(dropped) in str(refused.value)
        error = str(run_error(w, w.hand_made_audit("T1:T", step_drop(dropped))))
        assert "A column that a later step or a plot reads cannot be dropped through the audit" in error and "\n" not in error
        after = w.drop_built("T1:T", dropped)
    else:
        audit = w.copy_with("T1:T", step_drop(dropped))
        after = w.audit_built(audit)
    if needs_it:
        assert after.error and f'"{dropped}"' in after.error, after.error
        return
    assert not after.error
    assert lost_and_rest(before.tables["T2:T_t2"], after.tables["T2:T_t2"]) == ({dropped}, set(), True)
    assert "P:Q" in changed_tables(before, after)


def test_a_describe_after_a_drop_is_followed_and_gives_the_intended_table_with_the_column_gone_from_the_statistics(tmp_path):
    """Case e, describe: the step turns every column into statistics (the types change). The walk follows the column through it: the drop is written; the statistics of the dropped column
    are gone and those of the other columns are the same numbers."""
    w = world(tmp_path, {"T": NUMBERS, "B": B}, {"T": {"tier1": [], "tier2": [{"action": "polars_describe"}]}, "B": {}}, {}, {"P": plot("T")})
    assert not w.facts("T1:T", "q2").uncertain
    before, after = w.original_built().tables["T2:T_t2"], w.audit_built(w.copy_with("T1:T", step_drop("q2"))).tables["T2:T_t2"]
    assert lost_and_rest(before, after) == ({"q2"}, set(), True)


def test_a_pivot_after_an_unpivot_needs_the_column_the_index_names_and_the_drop_is_refused_with_a_plain_error_behind_it(tmp_path):
    w = world(tmp_path, {"T": T, "B": B}, {"T": {"tier1": [unpivot(["a", "b"], ["sample_id", "c"])], "tier2": [pivot(["sample_id", "c"])]}, "B": {}}, {}, {"Q": plot("T")})
    refusal(w, "T1:T", "variable")
    built = w.drop_built("T1:T", "variable")
    assert built.error and "variable" in built.error


# ------------------------------------------------------------------------------------------------------------------- the refusal names the columns it could not follow; the audit is undone by removing the step

def test_removing_a_written_audit_step_gives_the_recipe_and_its_tables_back(tmp_path):
    """A drop the app CAN follow (the column `a` that the later step does not name) is written; removing the step gives the recipe back unchanged."""
    w = world(tmp_path, {"T": T, "B": B}, {"T": {"tier1": [], "tier2": [{"action": "polars_fill_null", "columns": ["b"], "value": "zz"}]}, "B": {}}, {}, {"Q": plot("T")})
    audit = start_audit(w.original.raw, "1a2b3c4d")
    assert not w.facts("T1:T", "a").uncertain
    step_id = add_step(audit, "T1:T", step_drop("a"), "because", plans=w.plans)
    assert audit.recipe != w.original.raw
    remove_step(audit, step_id)
    assert audit.recipe == w.original.raw
    assert w.audit_built(audit).tables["T1:T"].equals(w.original_built().tables["T1:T"])


def test_a_drop_of_two_columns_names_only_the_one_the_app_cannot_follow(tmp_path):
    w = world(tmp_path, {"T": T, "B": B}, {"T": {"tier1": [], "tier2": [unpivot(["a"], ["sample_id", "c"])]}, "B": {}}, {}, {"Q": plot("T")})
    said = key_drop.key_drop_problem(w.original.raw, "T1:T", ["a", "c"], w.plans)
    assert said and "the column 'a' at T1: T" in said and "'c'" not in said, "c passes the unpivot as an index: it is followed"


# ------------------------------------------------------------------------------------------------------------------- h and i: what changes without an error

def test_a_same_named_column_of_a_join_changes_meaning_after_the_drop_and_the_refusal_says_so_before_anything_is_written(tmp_path):
    """Case h, the one that a build does not stop on: A and B both have `lab`; the join gave B's the suffix `_right`. Dropped from A, B's `lab` keeps its name, and a plot that draws
    `lab` now draws B's values (the plot IS drawn). Here the walk is unsure too (an unpivot of another column in tier 2 of A), so the drop is refused and the sentence names the clash:
    a plot would read the other table's column under the same name, never that the plot cannot be drawn (the review of 2026-11-21 found that false sentence)."""
    left = tsv_frame(sample_id=["s1", "s2", "s3"], lab=["A1", "A2", "A3"], x=["x1", "x2", "x3"])
    right = tsv_frame(sample_id=["s1", "s2", "s3"], lab=["B1", "B2", "B3"])
    w = world(tmp_path, {"T": left, "B": right}, {"T": {"tier1": [], "tier2": [unpivot(["x"], ["sample_id"])]}, "B": {}},
              {"J": join_of("T", "B", steps=[join_step("B")])}, {"P": plot("J", x="lab"), "Q": plot("T")})
    assert w.facts("T1:T", "lab").uncertain
    said = refusal(w, "T1:T", "lab")
    assert "'lab_right'" in said and "table B" in said and "under the name 'lab'" in said and "the plot 'P' draws 'lab'" in said
    assert "cannot be drawn" not in said and "with no error" not in said
    before, after = w.original_built().tables["P:P"], w.drop_built("T1:T", "lab").tables["P:P"]
    assert before["lab"].to_list() == ["A1", "A2", "A3"] and "lab_right" in before.columns
    assert after["lab"].to_list() == ["B1", "B2", "B3"] and "lab_right" not in after.columns, "a plot that draws lab is still drawn, with the other table's values: that is what the sentence says"


TOTAL = with_columns(total="pl.sum_horizontal(pl.all().exclude('sample_id'))")


def test_a_formula_that_takes_every_column_computes_on_one_column_less_with_no_error_and_the_warning_names_its_step(tmp_path):
    """Case i: `pl.all()`, `pl.exclude(..)` and `pl.col(<type>)` take the columns that exist when the step runs, so the total of three columns becomes the total of two, and nothing
    fails. The app does not read the formula (D-0356): the drop is accepted, the warning names the step before the user adds it (D-0927), and the trial measures the change
    (`test_drop_measured_at_try.py`)."""
    certain = world(tmp_path / "certain", {"T": NUMBERS, "B": B}, {"T": {"tier1": [], "tier2": [TOTAL]}, "B": {}}, {}, {"P": plot("T")})
    assert not certain.facts("T1:T", "q2").uncertain and key_drop.key_drop_problem(certain.original.raw, "T1:T", ["q2"], certain.plans) is None
    steps = key_drop.DropGate(certain.original.raw, certain.plans).formula_steps("T1:T", ["q2"])
    assert len(steps) == 1 and "polars_with_columns" in steps[0] and steps[0] in key_drop.drop_warning(steps)
    before, after = certain.original_built().tables["T2:T_t2"], certain.audit_built(certain.copy_with("T1:T", step_drop("q2"))).tables["T2:T_t2"]
    assert before["total"].to_list() == [111, 222, 333] and after["total"].to_list() == [101, 202, 303], "another total, no error"


def test_a_formula_that_takes_every_column_after_a_drop_the_app_cannot_follow_is_refused_and_would_have_changed_the_same_way(tmp_path):
    unsure = world(tmp_path / "unsure", {"T": NUMBERS, "B": B}, {"T": {"tier1": [], "tier2": [TOTAL]}, "B": {}}, {},
                   {"P": plot("T"), "R": plot("T", tier3=[unpivot(["q1"], ["sample_id"])])})
    assert unsure.facts("T1:T", "q2").uncertain, "q2 also flows into the plot R, whose unpivot the walk does not read"
    said = refusal(unsure, "T1:T", "q2")
    assert "step 1 of T3: R_t3 (of T) (polars_unpivot)" in said
    assert unsure.drop_built("T1:T", "q2").tables["T2:T_t2"]["total"].to_list() == [101, 202, 303]


# ------------------------------------------------------------------------------------------------------------------- f: the shipped recipes

SHIPPED = ("1_test_data_ST22_dummy", "figshare_integration")


def uncertain_places(recipe_id, with_plan):
    orch, loaded, graph, book = shipped(recipe_id)
    gate = key_drop.DropGate(loaded.raw, book if with_plan else None)
    found = []
    for nid in graph.nodes():
        if graph.node(nid).kind == "DS" or nid.split(":", 1)[1] == "metadata_schema":    # D-0632: the metadata table is not an audit place, so it holds no place to test
            continue
        for name in book.get(nid, len(graph.node(nid).steps)).names:
            facts = gate.facts(nid, name)
            if facts.uncertain:
                found.append((nid, name))
    return orch, loaded, book, found


def blind_only_places():
    """The places that only a gate with no plan finds unsure and that the plan shows to be join keys: found by running the walk on every shipped recipe, read-only."""
    out = []
    for recipe_id in SHIPPED:
        orch, loaded, book, blind = uncertain_places(recipe_id, with_plan=False)
        certain = key_drop.DropGate(loaded.raw, book)
        out += [(recipe_id, nid, name) for nid, name in blind if certain.facts(nid, name).refused]
    return out


def test_the_places_of_the_shipped_recipes_that_the_walk_cannot_follow_without_the_plan_are_six_refused_blind_and_refused_as_join_keys_by_the_run(tmp_path):
    """Case f, part 1: the five of the review of 2026-11-20 (four of them in the demo recipe) and, since the best hit of D-0776, the hit tables ResFinder and PlasmidFinder (the PlasmidFinder table was added to the demo recipe on 2026-11-29). Blind, the gate refuses each as a column the app cannot follow; a copy that
    holds it past the gate is refused by the run, which composes the plan and says the join that reads the key, before building anything: always a plain sentence, never a table."""
    places = blind_only_places()
    # part 2 of the best hit (D-0776) took the number from 8 to 11: the hit tables read the sample id through a window and a row number, which the blind walk does not read. RECIPES-CONSOLIDATE-ST22 (2026-11-29): the three recipes that
    # held 5 of the 11 were dropped (`demo_abromics` 1, `1_Abromics_general_pipeline` 3, `2_test_data_ST22_dummy` 2: their hit tables) and the demo recipe got the PlasmidFinder table (+1): 11 - 6 + 1 = the 6 places of the demo recipe
    assert len(places) == 6 and {r for r, _, _ in places} == {DEMO}
    assert {(p, c) for _, p, c in places} == {("T1:Summary", "sample_id"), ("T1:ResFinder", "sample_id"), ("T1:PlasmidFinder", "sample_id"), ("T1:MLST", "sample_id"), ("T1:VirulenceFinder", "sample_id"), ("T1:VirulenceFinder", "VF_gene")}
    for index, (recipe_id, place, column) in enumerate(places):
        orch, loaded, book, _ = uncertain_places(recipe_id, with_plan=False)
        audit = start_audit(loaded.raw, "1a2b3c4d")
        with pytest.raises(AuditCopyError, match=f"The app cannot YET follow the column '{column}' at {re.escape(place_name(loaded.raw, place))}"):
            add_step(audit, place, step_drop(column), "because")
        assert audit.created == 0
        held = start_audit(loaded.raw, "1a2b3c4d")
        held.recipe = with_audit_steps(loaded.raw, [AuditStep(place, "audit_1a2b3c4d_1", {**step_drop(column), "id": "audit_1a2b3c4d_1", "comment": "because"})])
        with pytest.raises(AuditRunError) as raised:
            run_audit(orch, recipe_id, held.recipe, tmp_path / recipe_id / "orig", tmp_path / recipe_id / f"aud{index}")
        text = str(raised.value)
        assert "read as a join key by" in text and f"the column {column!r} at {place_name(loaded.raw, place)}" in text and "Resolved plan" not in text and "\n" not in text, text


# the seventeen places of `1_test_data_ST22_dummy` that stay unsure WITH the plan (the columns that flow into an unpivot the walk does not read; `ST` at T1: Summary is one of them since the
# walk follows a select that names a column with a space or a bracket; the two places of the metadata table are gone since it
# is not an audit place, D-0632: they were one INTENDED and one PLAIN): eight drops are INTENDED (six vanish at
# the unpivot and change nothing after it; two are the marker columns of the completion of the ids, which flow on to the tables the joins publish and are gone there, D-0613), nine are
# named by an unpivot or a later step and stop the build (PLAIN). The marker columns were not there before the completion of the ids: they are the three places added to the fifteen.
INTENDED_UNPIVOT = {("T1:Summary_quality", c) for c in ("quality_module", "taxon", "genotype", "phenotype", "cge_phenotype", "plasmid")}
MARKER_PLACES = {("T1:Summary_quality", "Summary_quality_not_in_original_data"), ("T1:Quast", "Quast_not_in_original_data")}   # the metadata's own marker place is gone: it is not a place (D-0632)
INTENDED = INTENDED_UNPIVOT | MARKER_PLACES


def test_the_places_of_the_demo_recipe_that_stay_unsure_with_the_plan_are_all_refused_and_the_engine_would_give_eight_intended_tables_and_nine_plain_errors(tmp_path):
    """Case f, part 2, on the shipped demo recipe and its data, read only (the stored tables of each build are in `tmp_path`). Each place is refused by `add_step` with the plan; the engine's
    verdict on the drop, written as a step of the author in a copy of the recipe held in memory, is kept as a fact: six drops vanish at the unpivot and change nothing after it, two
    are marker columns of the completion of the ids (gone from the tables that carry them, also from the table of a plot), nine are named by an unpivot or a later step and stop the build."""
    orch, loaded, book, places = uncertain_places(DEMO, with_plan=True)
    assert len(places) == 17 and INTENDED <= set(places)
    before = build_all(orch, DEMO, loaded, tmp_path / "orig")
    assert not before.error
    intended, plain = [], []
    for index, (place, column) in enumerate(places):
        audit = start_audit(loaded.raw, "1a2b3c4d")
        with pytest.raises(AuditCopyError, match=f"The app cannot YET follow the column '{column}' at {re.escape(place_name(loaded.raw, place))}"):
            add_step(audit, place, step_drop(column), "because", plans=book)
        assert audit.created == 0 and audit.recipe == loaded.raw
        after = build_all(orch, DEMO, author_version(loaded, with_author_step(loaded.raw, place, step_drop(column))), tmp_path / f"drop{index}")
        if after.error:
            assert column in after.error, (place, column, after.error)
            plain.append((place, column))
            continue
        table = place.split(":", 1)[1]
        changed = changed_tables(before, after)
        assert f"T1:{table}" in changed, (place, column, changed)
        if (place, column) not in MARKER_PLACES:   # a marker column is published to the tables of the plots that read it: it is gone from them too
            assert not any(name.startswith("T3:") for name in changed), (place, column, changed)
        assert all(lost_and_rest(before.tables[name], after.tables[name]) == ({column}, set(), True) for name in changed), (place, column, changed)
        intended.append((place, column))
    assert set(intended) == INTENDED and len(plain) == 9, (len(intended), len(plain))


def test_the_run_of_a_shipped_recipe_without_audit_steps_still_reuses_the_originals(tmp_path):
    orch, loaded, book, _ = uncertain_places(DEMO, with_plan=True)
    run = run_audit(orch, DEMO, start_audit(loaded.raw, "1a2b3c4d").recipe, tmp_path / "orig", tmp_path / "aud")
    assert run.affected_plots == [] and run.built_tables == []


# ------------------------------------------------------------------------------------------------------------------- the way out the refusal offers is built from facts (round 3, review 2 of 2026-11-21)

def suggestion_of(said: str) -> str:
    """The remedy part of a refusal: the text after the label."""
    assert said.count("Suggestion:") == 1 and said.endswith("."), said
    return said.split("Suggestion:", 1)[1]


def offered_places(w, place: str, column: str, *, blind: bool = False):
    """The ways out the gate offers for the refused drop (`DropGate.ways_out`): `(place, the name of the column there)`, plots' own tables only."""
    return key_drop.DropGate(w.original.raw, None if blind else w.plans).ways_out(place, column)


def figures_of(raw: dict, place: str) -> set:
    """The tables of the figures that read `place`: a plot reads the table of its place, so it changes with it (a plot owns no table, D-1456)."""
    graph = build_graph(raw)
    return {child for child in graph.children(place) if graph.node(child).kind == "P"}


def assert_every_way_out_is_written_and_builds(w, place: str, column: str):
    """The sentence may never advise a step that fails: each offered place takes the drop of the column under the name it has there (`add_step`) and the engine builds the table meant,
    with that column gone from THAT plot's table and every other column of every other table as before."""
    ways = offered_places(w, place, column)
    assert ways, "the case needs a way out"
    before = w.original_built()
    for way, name in ways:
        assert way.startswith("T3:"), "only a plot's own table is ever offered"
        audit = start_audit(w.original.raw, "1a2b3c4d")
        add_step(audit, way, step_drop(name), "because", plans=w.plans)
        after = w.audit_built(audit)
        assert not after.error, (way, after.error)
        assert changed_tables(before, after) == {way} | figures_of(w.original.raw, way), (way, changed_tables(before, after))
        assert lost_and_rest(before.tables[way], after.tables[way]) == ({name}, set(), True)
    return ways


NO_PLACE = "the app finds no place where it can show that this drop works, so none can be written for now"
SCOPE = "removes the column for that plot only; the column stays in the other tables and plots"


def test_the_refusal_of_a_melted_column_offers_nothing_and_does_not_claim_what_it_cannot_prove(tmp_path):
    """`a` is melted by the unpivot of the tier 2, so after it `a` is a value of `variable`. No place is offered (a drop at the plot's named T3 is an engine error, run here); the sentence
    says only that the app finds no place it can show, with no claim about tables and no scope clause (there is no place to be scoped)."""
    w = world(tmp_path, {"T": T, "B": B}, {"T": {"tier1": [], "tier2": [unpivot(["a", "b"], ["sample_id", "c"])]}, "B": {}}, {}, {"Q": plot("T", tier3=[HEAD])})
    assert offered_places(w, "T1:T", "a") == ()
    built = w.drop_built("T3:Q_t3", "a")
    assert built.error and '"a" not found' in built.error, "the premise: a drop of a melted column at the plot's table fails"
    said = refusal(w, "T1:T", "a")
    advice = suggestion_of(said)
    assert NO_PLACE in advice and "YET" in said
    assert "no longer a column" not in said and "only possible before" not in said and "of any table" not in said
    assert SCOPE not in said and "T3: Q_t3" not in advice and "cannot be drawn" not in said and "row filter" not in said


def test_the_refusal_of_a_column_that_survives_at_one_plot_offers_only_that_plot_and_says_the_scope(tmp_path):
    """`q2` is refused at T1: T because the unpivot of plot R is not read, but it still exists in the table of plot P, which nothing is built after. That plot's table is the only place named
    (never T1 or T2 places, never R where it is gone); the drop is written there and the engine builds the table meant. The sentence says the drop removes the column for that plot only."""
    w = world(tmp_path, {"T": NUMBERS, "B": B}, {"T": {"tier1": [], "tier2": [TOTAL]}, "B": {}}, {},
              {"P": plot("T", tier3=[HEAD]), "R": plot("T", tier3=[unpivot(["q1"], ["sample_id"])])})
    assert assert_every_way_out_is_written_and_builds(w, "T1:T", "q2") == (("T3:P_t3", "q2"),)
    said = refusal(w, "T1:T", "q2")
    advice = suggestion_of(said)
    assert "T3: P_t3" in advice and SCOPE in advice and "T3: R_t3" not in advice and "T2: " not in advice and "T1: " not in advice
    assert "no longer a column" not in said and NO_PLACE not in advice


def test_a_renamed_column_is_offered_at_the_plot_under_the_name_it_has_there_and_the_drop_builds(tmp_path):
    """`q2` renamed to `w` in tier 2: the sentence never says the column is no longer a column; it offers the plot's table only because the walk links `w` to `q2` and the plan shows it there,
    and the suggestion names `w`, the name at that table; a drop of `w` there builds with exactly that column gone."""
    rename = {"action": "polars_rename", "mapping": {"q2": "w"}}
    w = world(tmp_path, {"T": NUMBERS, "B": B}, {"T": {"tier1": [], "tier2": [TOTAL, rename]}, "B": {}}, {},
              {"P": plot("T", tier3=[HEAD]), "R": plot("T", tier3=[unpivot(["q1"], ["sample_id"])])})
    assert assert_every_way_out_is_written_and_builds(w, "T1:T", "q2") == (("T3:P_t3", "w"),)
    said = refusal(w, "T1:T", "q2")
    assert "T3: P_t3" in said and "'w'" in suggestion_of(said) and SCOPE in said
    assert "no longer a column" not in said and "of any table" not in said


def test_a_plot_that_draws_the_column_is_not_offered_and_the_sentence_says_no_place(tmp_path):
    """P draws q2: a drop of q2 at P's table would stop the plot, so it is not offered."""
    w = world(tmp_path, {"T": NUMBERS, "B": B}, {"T": {"tier1": [], "tier2": [TOTAL]}, "B": {}}, {},
              {"P": plot("T", x="q2", tier3=[HEAD]), "R": plot("T", tier3=[unpivot(["q1"], ["sample_id"])])})
    assert offered_places(w, "T1:T", "q2") == (), "P draws q2"
    assert any(c.code == PLOT_USES_COLUMN for c in key_drop.DropGate(w.original.raw, w.plans)._index.drop_consequences("T3:P_t3", "q2")), "the walk reads the plot that draws it"
    said = refusal(w, "T1:T", "q2")
    assert NO_PLACE in said and SCOPE not in said


def test_without_the_engines_plan_nothing_is_offered_and_the_sentence_says_the_app_finds_no_place(tmp_path):
    """The declared plan is not proof enough: blind, even a case where the recipe itself shows the column at a plot's table offers nothing."""
    w = world(tmp_path, {"T": NUMBERS, "B": B}, {"T": {"tier1": [], "tier2": [TOTAL]}, "B": {}}, {},
              {"P": plot("T", tier3=[HEAD]), "R": plot("T", tier3=[unpivot(["q1"], ["sample_id"])])})
    assert offered_places(w, "T1:T", "q2", blind=True) == ()
    said = refusal(w, "T1:T", "q2", blind=True)
    assert NO_PLACE in suggestion_of(said) and SCOPE not in said and "T3: P_t3" not in suggestion_of(said)
    w2 = join_world(tmp_path / "j", [FILL])
    said2 = refusal(w2, "T1:T", "a", blind=True)
    assert NO_PLACE in suggestion_of(said2) and SCOPE not in said2


def only_figures_read(raw: dict, place: str) -> bool:
    """The one rule of a way out: nothing but figures is built from the place (so a later step or formula cannot break), the place has at least one reader."""
    graph = build_graph(raw)
    children = graph.children(place)
    return bool(children) and all(graph.node(child).kind == "P" for child in children)


def test_no_t1_or_t2_place_is_ever_offered_because_a_later_formula_may_read_the_column(tmp_path):
    """The review's case on the demo recipe: `n50` at T1: Quast no longer offers T1:QA_population_zscore (a later formula may read it, never read by the app, D-0356), nor any place that something else than a figure reads."""
    orch, loaded, book, found = uncertain_places(DEMO, with_plan=True)
    gate = key_drop.DropGate(loaded.raw, book)
    assert ("T1:Quast", "n50") in found
    assert all(only_figures_read(loaded.raw, p) for p, _ in gate.ways_out("T1:Quast", "n50"))
    said = gate.problem("T1:Quast", ["n50"])
    assert place_name(loaded.raw, "T1:QA_population_zscore") not in suggestion_of(said), "a table a later formula reads is never offered"
    assert place_name(loaded.raw, "T2:n50_with_zscore") in suggestion_of(said), "a named T2 that only figures read is a last place and is offered (D-1456: a plot owns no table)"
    for place, column in found:
        assert all(only_figures_read(loaded.raw, p) for p, _ in gate.ways_out(place, column)), (place, column)


def test_every_way_out_of_every_refusal_of_the_demo_recipe_is_written_and_built_and_changes_only_that_plots_table(tmp_path):
    """The shipped demo recipe with the engine's plan: for EVERY refusal, EVERY offered plot table takes the drop (written), the engine builds, and the result against the original is exactly
    that column gone from that plot's table and nothing else changed (every other table and column identical). The count is asserted above zero so that the test cannot pass empty."""
    orch, loaded, book, found = uncertain_places(DEMO, with_plan=True)
    assert found
    gate = key_drop.DropGate(loaded.raw, book)
    before = build_all(orch, DEMO, loaded, tmp_path / "orig")
    assert not before.error
    offered = 0
    for index, (place, column) in enumerate(found):
        for j, (way, name) in enumerate(gate.ways_out(place, column)):
            audit = start_audit(loaded.raw, "1a2b3c4d")
            add_step(audit, way, step_drop(name), "because", plans=book)
            after = build_all(orch, DEMO, loaded_from_resolved(loaded, audit.recipe, book), tmp_path / f"a{index}_{j}")
            assert not after.error, (place, column, way, after.error)
            assert changed_tables(before, after) == {way} | figures_of(loaded.raw, way), (place, column, way, changed_tables(before, after))
            assert lost_and_rest(before.tables[way], after.tables[way]) == ({name}, set(), True), (place, column, way)
            offered += 1
    assert offered > 0


# ------------------------------------------------------------------------------------------------------------------- a plot broken by an audit step upstream (review 2, finding F1)

SELECT_C = {"action": "polars_with_columns", "named_exprs": {"c2": "pl.col('c')"}}      # a formula: the gate does not read inside it, so the drop can be written (D-0356, D-0927)


def assert_one_line_without_plan(text: str):
    assert "\n" not in text and "Resolved plan" not in text and "SCAN" not in text and "PROJECT" not in text and "Traceback" not in text, text


def test_a_plot_broken_by_an_audit_step_of_its_tables_gives_the_plain_line_that_names_the_step_the_place_the_plot_and_the_column(tmp_path):
    """The plot Q has its own tier 3 step that reads `c` in a formula; an audit step at T2: T_t2 drops `c`. The plot's table then fails when it is collected. The run says which audit step caused it, in
    one line, as it does for a table (before this round the plot passed only its own place, so the step was not found and the engine's text, with its plan, was raised).
    MUTATION RF1 (the plot passes only [T3:Q] again) fails here."""
    w = world(tmp_path, {"T": T, "B": B}, {"T": {"tier1": [], "tier2": [with_columns(z="pl.lit(1)")]}, "B": {}}, {}, {"Q": plot("T", tier3=[SELECT_C])})
    audit = w.copy_with("T2:T_t2", step_drop("c"))
    error = run_error(w, audit)
    text = str(error)
    assert isinstance(error, AuditRunError) and error.step_id == "audit_1a2b3c4d_1" and error.place == "T2:T_t2"
    assert text.startswith("The audit step audit_1a2b3c4d_1 at T2: T_t2 (of T) cannot be applied: ") and "T3: Q_t3 (of T)" in text and '"c"' in text, text
    assert_one_line_without_plan(text)


def test_a_plot_that_fails_on_its_own_step_names_the_plot_and_that_step_and_blames_no_audit_step(tmp_path):
    """The author's own tier 3 step names a column that does not exist; an unrelated audit step (a row filter at T1: T) changes the plot's key. The failure is the author's, and no audit step is at
    or below the faulty place: the run is not refused (FROM-EXPORT-FIX, the rule of HOME and the export), the plot is left out, and when the plot is asked for, its error names the plot's own
    place and step, and no audit step."""
    w = world(tmp_path, {"T": T, "B": B}, {"T": {"tier1": [], "tier2": [with_columns(z="pl.lit(1)")]}, "B": {}}, {},
              {"Q": plot("T", tier3=[{"action": "polars_select", "exprs": ["sample_id", "nope"]}])})
    result = w.run(w.copy_with("T1:T", {"action": "modif_filter", "column": "a", "op": "ne", "value": "zz", "na": "keep"}))
    assert not result.plots["Q"].affected, "a plot that cannot be drawn is not one an audit step reached"
    with pytest.raises(Exception) as raised:
        result.plot_table("Q")
    text = str(raised.value)
    assert "T3: Q_t3" in text and "polars_select" in text and '"nope"' in text, text
    assert "audit_1a2b3c4d" not in text and "audit step" not in text, text      
    from app.modules.plot_error_figure import plot_error_line
    line = plot_error_line(w.original.raw, "Q", raised.value)                    # what the data preview and the figure show: ONE plain line, the engine's sentence without its plan
    assert '"nope"' in line, line
    assert_one_line_without_plan(line)


def test_the_refusal_sentence_carries_the_engines_plain_sentence_without_its_plan(tmp_path):
    """When the engine's plan of a place failed, the refusal quotes the engine's own sentence but never its plan dump (several lines of `SCAN` and `PROJECT`)."""
    w = world(tmp_path, {"T": T, "B": B}, {"T": {"tier1": [], "tier2": [with_columns(z="pl.lit(1)")]}, "B": {}}, {},
              {"Q": plot("T", tier3=[{"action": "polars_select", "exprs": ["sample_id", "nope"]}])})
    audit = start_audit(w.original.raw, "1a2b3c4d")
    with pytest.raises(AuditCopyError) as raised:
        add_step(audit, "T1:T", step_drop("b"), "because", plans=w.plans)
    text = str(raised.value)
    assert text.startswith("The recipe is at fault, not an audit step: the place T3: Q_t3 (of T) cannot be built") and '"nope"' in text, "the engine's own failure is the recipe's fault, said as the export says it"
    assert "The drop of the column 'b' at T1: T cannot be judged because T3: Q_t3 (of T) cannot be built" in text
    assert_one_line_without_plan(text)
