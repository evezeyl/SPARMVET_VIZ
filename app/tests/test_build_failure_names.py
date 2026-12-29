"""A build that fails says which table, which tier and which step (opening-build, D-0326, D-0327; D-0176).

Polars raises its own error when a stored table is computed: it names a column or a value but neither the table nor the step, and it
carries the plan of the query. `build_failure` finds the first step that fails (a prefix of the steps at a time, after a failure only)
and the orchestrator raises the plain error. Two bare engine errors were seen on the shipped data: a tier 2 step that names a column
that is not there, and a tier 1 cast of a value that does not fit (the file declares text, the step casts to a number).

What is proved, on a staged recipe built in the test (a table T, a join C that reads it, a plot P; no shipped recipe changes):
- a tier-2 step that names a missing column: the error names the tier, the table, the step number and its action, and the column;
- a tier-1 cast of a value that does not fit, in a source table: the error names the table, the tier and the step, never the join that read it;
- the same cast written in the join: the error names the join;
- a tier-3 step: the plot, the step; and nothing is stored for a table that failed (no file, no key that could be served);
- the engine's plan ("Resolved plan") is left out of every message; a build that works is not run twice (the prefixes are tried only after a failure);
- `first_failing_step` names the step to correct, also when a later step drops the column of an earlier value that does not fit; when it cannot be sure (two
  such faults) it gives no number, and the sentence names the table and the tier only.

Mutation index (each seen failing): MUTATION F1 the orchestrator re-raises the bare engine error (no explanation) -> the first four tests fail;
MUTATION F2 `first_failing_step` returns the last step -> the step numbers fail.
MUTATION F3 `first_failing_step` searches by halving -> the dropped-column tests fail.
MUTATION F4 `first_failing_step` walks on past a start with another error -> the "no number" tests fail.
MUTATION F5 the start is not run again on the column of the error -> the several-columns tests give more than one answer.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_build_failure_names.py -q
"""
import json
import re
from pathlib import Path

import polars as pl
import pytest

from utils.build_failure import first_failing_step, short_engine_text
from utils.table_keys import clear_data_analysis_recipe_cache
from app.tests.listed_data import list_data
from app.modules.orchestrator import DataOrchestrator
from utils.errors import IngestionError, TransformationError

DATA = "sample_id\tgroup\tscore\ns1\tA\t1\ns2\tA\t2\ns3\tB\t3\ns4\tB\t4\ns5\tB\tabc\n"   # the last score is not a number
CAST_SCORE = {"action": "polars_cast", "columns": ["score"], "dtype": "Float64"}
DROP_NOPE = {"action": "polars_drop", "columns": ["no_such_column"]}
KEEP_ALL = {"action": "modif_filter", "column": "sample_id", "op": "ne", "value": "never", "na": "keep"}


class World:
    """A table T (score declared as TEXT, so the file is read), the join C that reads it, the plot P on C. Each tier takes the steps given."""

    def __init__(self, root: Path, *, t1=(), c1=(), c2=(), p3=(), data=DATA):
        self.root = root
        self.data_dir = root / "data"
        self.recipes = root / "recipes"
        self.anchors = root / "anchors"
        for d in (self.data_dir, self.recipes, self.anchors):
            d.mkdir(parents=True, exist_ok=True)
        (self.data_dir / "T.tsv").write_text(data)
        # a place of tier 2 or 3 is written only with steps (F08); a named T3 reads a named T2, so steps at tier 3 give the T2 a keep-all step when it has none
        c2 = list(c2) or ([KEEP_ALL] if p3 else [])
        tier2 = f"    tier2:\n      C_t2: {{ui_label: C two, from: C, steps: {json.dumps(list(c2))}}}\n" if c2 else ""
        tier3 = f"    tier3:\n      P_t3: {{ui_label: P three, from: C_t2, steps: {json.dumps(list(p3))}}}\n" if p3 else ""
        self.plot_from = "P_t3" if p3 else "C_t2" if c2 else "C"
        (self.recipes / "tiny.yaml").write_text(f"""id: tiny
info: {{ui_label: Tiny}}
data_engine: python-polars
plot_engine: python-plotnine
data_schemas:
  T:
    source: {{type: local_tsv, path: {self.data_dir / 'T.tsv'}}}
    null_values: []
    strip: false
    completion: {{marker: T_not_in_original_data, meaning: no result for this entity}}
    input_fields:
      sample_id: {{original_name: sample_id, type: String, is_entity_id: true}}
      group: {{original_name: group, type: String}}
      score: {{original_name: score, type: String}}
    tier1: {{steps: {json.dumps(list(t1))}}}
joins:
  C:
    ui_label: C
    from: [T]
    tier1: {{steps: {json.dumps(list(c1))}}}
{tier2}{tier3}analysis_groups:
  g:
    ui_label: G
    plots:
      P:
        ui_label: P
        from: {self.plot_from}
        mapping: {{x: group}}
        layers:
          - name: plotnine_geom_bar
            params: {{}}
""")
        list_data(self.recipes / "tiny.yaml", base=self.data_dir)      # W5: the file is listed in the example-data file
        clear_data_analysis_recipe_cache()
        self.orch = DataOrchestrator(self.recipes, example_base=self.data_dir)

    def keys(self):
        return self.orch.compute_data_analysis_recipe_keys("tiny")

    def tier1(self):
        return self.orch.materialize_tier1("tiny", "C", self.anchors / "C.parquet", keys=self.keys())

    def tier2(self):
        return self.orch.materialize_tier2("tiny", "C_t2", self.anchors / "C.parquet", keys=self.keys())

    def tier3(self):
        return self.orch.materialize_tier3("tiny", "P_t3", self.anchors, keys=self.keys())

    def stored(self) -> list:
        return sorted(p.name for p in self.anchors.iterdir())


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def test_a_tier2_step_that_names_a_missing_column_is_named_by_table_tier_and_step(tmp_path):
    world = World(tmp_path, c2=[KEEP_ALL, DROP_NOPE])
    with pytest.raises(TransformationError) as error:
        world.tier2()
    text = str(error.value)
    assert "T2: C two" in text and "step 2 ('polars_drop')" in text and "no_such_column" in text, text
    assert "Resolved plan" not in text and "\n" not in text, "the plan of the engine is left out and the message is one line"
    assert "'C_t2'" in error.value.tip
    assert not any("T2" in name for name in world.stored()), "a table that failed is not stored"


def test_a_tier1_cast_of_a_value_that_does_not_fit_is_named_by_the_source_table_and_the_step(tmp_path):
    world = World(tmp_path, t1=[KEEP_ALL, CAST_SCORE])
    with pytest.raises(TransformationError) as error:
        world.tier1()
    text = str(error.value)
    assert "T1: T cannot be built" in text and "step 2 ('polars_cast')" in text, text
    assert "abc" in text and "score" in text, "the engine's own words (the column and the value) are kept"
    assert "Resolved plan" not in text
    assert world.stored() == [], "nothing is stored for a table that failed"


def test_the_same_cast_in_the_join_is_named_by_the_join(tmp_path):
    world = World(tmp_path, c1=[KEEP_ALL, CAST_SCORE])
    with pytest.raises(TransformationError) as error:
        world.tier1()
    text = str(error.value)
    assert "T1: C cannot be built" in text and "step 2 ('polars_cast')" in text, text
    assert world.stored() == []


def test_a_tier3_cast_of_a_value_that_does_not_fit_is_named_by_the_plot_and_the_step(tmp_path):
    world = World(tmp_path, p3=[KEEP_ALL, CAST_SCORE])
    with pytest.raises(TransformationError) as error:
        world.tier3()
    text = str(error.value)
    assert "T3: P three" in text and "step 2 ('polars_cast')" in text, text
    assert not any("T3" in name for name in world.stored()), "the table of a plot whose build failed is not stored"


def test_a_recipe_that_works_is_not_explained_or_run_twice(tmp_path, monkeypatch):
    import app.shared.build as build
    calls = []
    monkeypatch.setattr(build, "first_failing_step", lambda *a, **k: calls.append(1))    # every tier is explained in app/shared/build.py (BP-S8b, BP-S8c)
    world = World(tmp_path, data=DATA.replace("abc", "5"), t1=[CAST_SCORE], c2=[KEEP_ALL], p3=[KEEP_ALL])
    assert world.tier3().collect().height == 5
    assert calls == [], "the steps are tried again only after a failure"


def _rows(k, bad_from):
    """A table of texts that are cast to numbers; from step `bad_from` on, one value does not fit."""
    return pl.LazyFrame({"x": ["1", "abc" if k >= bad_from else "2"]}).select(pl.col("x").cast(pl.Int64))


def test_a_value_that_does_not_fit_is_searched_from_the_longest_start_down():
    built = []

    def prefix(k):
        built.append(k)
        return _rows(k, 7)

    found = first_failing_step(prefix, 12)
    assert found is not None and found[0] == 7
    assert built == [12, 11, 10, 9, 8, 7, 6]
    assert first_failing_step(lambda k: pl.LazyFrame({"x": [1]}), 5) is None, "no step fails: no answer"
    assert first_failing_step(lambda k: pl.LazyFrame({"x": [1]}), 0) is None, "no steps: no answer"


def test_a_missing_column_is_found_without_computing_the_starts():
    def prefix(k):
        lf = pl.LazyFrame({"x": [1]})
        return lf.select("x") if k < 4 else lf.select("nope")

    assert first_failing_step(prefix, 9)[0] == 4


@pytest.mark.parametrize("count", [1, 3], ids=["one step", "three steps"])
def test_no_number_when_the_table_the_steps_start_from_cannot_be_computed(count):
    number, error = first_failing_step(lambda k: _rows(k, 0), count)
    assert number is None and "abc" in str(error)


# a cast that fails only when computed, a later step that drops its column (the cast is then never computed), and a step that really fails
DROP_SCORE = {"action": "polars_drop", "columns": ["score"]}
CAST_GROUP = {"action": "polars_cast", "columns": ["group"], "dtype": "Float64"}
DROP_GROUP = {"action": "polars_drop", "columns": ["group"]}
SELECT_NOPE = {"action": "polars_select", "exprs": ["sample_id", "nope"]}
PIVOT = {"action": "polars_pivot", "on": ["group"], "index": ["sample_id"], "values": ["score"], "aggregate_function": "first"}


@pytest.mark.parametrize("where", ["t1", "c1"], ids=["source table", "join"])
@pytest.mark.parametrize("steps, number", [
    ([CAST_SCORE, KEEP_ALL, DROP_SCORE, DROP_NOPE, KEEP_ALL], 4),
    ([CAST_SCORE, DROP_SCORE, KEEP_ALL, DROP_NOPE], 4),
    ([CAST_SCORE, KEEP_ALL, DROP_NOPE, DROP_SCORE], 3),
    ([KEEP_ALL, CAST_SCORE, KEEP_ALL, DROP_NOPE, KEEP_ALL, DROP_SCORE], 4),
    ([CAST_SCORE, SELECT_NOPE], 2),
    ([CAST_SCORE, KEEP_ALL, KEEP_ALL], 1),
    ([KEEP_ALL, CAST_SCORE], 2),
    ([CAST_SCORE, PIVOT], 1),
], ids=["dropped column, then a fault, then a step", "the fault is the last step", "the fault before the drop", "the fault in the middle",
        "a missing column after a value that does not fit", "the column stays", "the fault is the cast", "a step that computes after the cast"])
def test_the_step_number_when_a_later_step_drops_the_failing_column(tmp_path, where, steps, number):
    world = World(tmp_path, **{where: steps})
    with pytest.raises((IngestionError, TransformationError)) as error:
        world.tier1()
    assert f"step {number} (" in str(error.value), str(error.value)


@pytest.mark.parametrize("where, table", [("t1", "T1: T"), ("c1", "T1: C")], ids=["source table", "join"])
@pytest.mark.parametrize("steps", [[CAST_SCORE, CAST_GROUP, DROP_SCORE], [CAST_GROUP, CAST_SCORE, DROP_GROUP]], ids=["score first", "group first"])
def test_two_values_that_do_not_fit_get_no_number_rather_than_a_wrong_one(tmp_path, where, table, steps):
    world = World(tmp_path, **{where: steps})
    with pytest.raises(TransformationError) as error:
        world.tier1()
    text = str(error.value)
    assert f"{table} cannot be built (the app cannot tell which step is at fault): " in text, text
    assert not re.search(r"step \d", text) and "None" not in text and "conversion" in text, text
    assert "step the message names" not in error.value.tip and "Check the steps" in error.value.tip
    assert error.value.failed_at.step is None


CAST_BOTH = {"action": "polars_cast", "columns": ["score", "group"], "dtype": "Float64"}


@pytest.mark.parametrize("where", ["t1", "c1"], ids=["source table", "join"])
@pytest.mark.parametrize("steps", [[CAST_BOTH, KEEP_ALL], [CAST_BOTH, KEEP_ALL, KEEP_ALL], [CAST_BOTH, PIVOT]],
                         ids=["one step after", "two steps after", "a step that computes after"])
def test_one_step_with_bad_values_in_two_columns_gets_the_same_answer_every_time(tmp_path, where, steps):
    world = World(tmp_path, **{where: steps})
    said = set()
    for _ in range(30):      # the engine names one column or the other from run to run
        with pytest.raises((IngestionError, TransformationError)) as error:
            world.tier1()
        text = str(error.value)
        assert "step 1 ('polars_cast')" in text, text
        said.add(re.sub(r"column '\w+'.*", "", text))
    assert len(said) == 1, said


def test_the_engine_sentence_loses_its_plan_and_stays_short():
    class Boom(Exception):
        pass

    text = short_engine_text(Boom('"nope" not found\n\nResolved plan until failure:\n\n\t---> FAILED HERE\n' + "x" * 1000))
    assert text == '"nope" not found'
    assert len(short_engine_text(Boom("y" * 2000))) <= 410
