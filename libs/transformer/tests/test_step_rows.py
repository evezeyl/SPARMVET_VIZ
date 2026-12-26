"""A step that would make more lines than the limit is refused before it makes them (`transformer.step_rows`). The limits are small, set for the test."""
import math

import polars as pl
import pytest

import transformer.actions  # noqa: F401  (registers the actions)
from transformer import step_rows
from transformer.data_assembler import DataAssembler
from transformer.data_wrangler import DataWrangler
from transformer.registry import get_action_function
from utils import size_limits
from utils.errors import TransformationError

# the key "a" is on 5 lines of A and 4 lines of B: 20 pairs; one line of each has no partner
A = pl.LazyFrame({"k": ["a"] * 5 + ["b"], "x": range(6)})
B = pl.LazyFrame({"k": ["a"] * 4 + ["c"], "y": range(5)})


def run(action: str, lf=A, **spec):
    return get_action_function(action)(lf, {"action": action, **spec}).collect()


def join(how: str, lf=A, right=B, **spec):
    keys = {"maintain_order": "left_right"} if how == "cross" else {"on": ["k"], "maintain_order": "left_right"}
    return run("polars_join", lf, right_ingredient="B", __right_df__=right, how=how, **keys, **spec)


def under_and_over(rows: int, step):
    """The step gives its `rows` lines when the limit is that number, and is refused when the limit is one less."""
    with size_limits.using(max_step_rows=rows):
        assert step().height == rows
    with size_limits.using(max_step_rows=rows - 1):
        with pytest.raises(TransformationError) as caught:
            step()
    said = str(caught.value)
    assert f"at most {rows - 1:,} lines in one step" in said and "size_limits.max_step_rows" in said, said
    return said


@pytest.mark.parametrize("how, rows", [("inner", 20), ("left", 21), ("right", 21), ("full", 22)])
def test_a_join_is_counted_as_polars_makes_it(how, rows):
    said = under_and_over(rows, lambda: join(how))
    assert f"would make {rows:,} lines" in said and "with the table 'B'" in said
    assert "on the key 'k'" in said


def test_a_cross_join_is_counted_as_every_line_with_every_line():
    """Asked of the check itself: `polars_join` wants `on` or `left_on` today, so a recipe cannot write `how: cross`."""
    with size_limits.using(max_step_rows=30):
        step_rows.guard_join(A.head(5), B, {"how": "cross"}, None, "B").collect()
    with size_limits.using(max_step_rows=29):
        with pytest.raises(TransformationError, match="Joining every line of the table at this step with the table 'B' would make 30 lines"):
            step_rows.guard_join(A, B, {"how": "cross"}, None, "B").collect()


def test_keys_of_two_names_and_missing_values_as_polars_makes_them():
    left = pl.LazyFrame({"p": [None, None, "a"], "x": [1, 2, 3]})
    right = pl.LazyFrame({"q": [None, None, None, "a"], "y": [1, 2, 3, 4]})

    def step(nulls_equal):
        return run("polars_join", left, right_ingredient="B", __right_df__=right, how="inner", maintain_order="left_right", left_on=["p"], right_on=["q"], nulls_equal=nulls_equal)
    assert "on the key 'p' = 'q'" in under_and_over(7, lambda: step(True))
    with size_limits.using(max_step_rows=1):
        assert step(False).height == 1          # an empty key has no partner: one line, under any limit


def test_a_join_that_does_not_grow_the_table_is_never_refused():
    """The usual join: one line of B for each key value. The lines were there before the step."""
    one_each = pl.LazyFrame({"k": ["a", "b"], "y": [1, 2]})
    with size_limits.using(max_step_rows=2):
        assert join("left", right=one_each).height == 6
        assert join("inner", right=one_each).height == 6
        assert join("semi").height == 5 and join("anti").height == 1


def test_a_join_of_tables_without_lines():
    with size_limits.using(max_step_rows=1):
        assert join("inner", A.head(0)).height == 0
        assert join("inner", right=B.head(0)).height == 0
        step_rows.guard_join(A, B.head(0), {"how": "cross"}, None, "B").collect()


def test_a_join_whose_table_cannot_be_run_fails_with_its_own_words():
    broken, right = A.with_columns(pl.col("k").cast(pl.Int64)), B.with_columns(pl.col("k").cast(pl.Int64))
    with size_limits.using(max_step_rows=1):
        with pytest.raises(pl.exceptions.InvalidOperationError):
            join("inner", broken, right)


def test_the_assembler_names_both_tables_and_the_key():
    with size_limits.using(max_step_rows=19):
        with pytest.raises(TransformationError) as caught:
            DataAssembler({"samples": A, "genes": B}, recipe_id="r", join_id="j").assemble([{"action": "polars_join", "right_ingredient": "genes", "on": ["k"], "how": "inner", "maintain_order": "left_right"}]).collect()
    assert "the table 'samples' (as it is at this step) with the table 'genes' on the key 'k' would make 20 lines" in str(caught.value)


def test_join_on_conditions():
    def step():
        return run("modif_join_where", right_ingredient="B", __right_df__=B, predicates=["pl.col('x') >= pl.col('y')"])
    rows = step().height
    assert 1 < rows < 30
    assert f"would make more than {rows - 1:,} lines" in under_and_over(rows, step)


def test_join_on_conditions_counted_in_parts_that_stay_under_the_limit():
    """More pairs than the limit, few that meet the condition: the pairs are counted a part at a time and the join is made."""
    with size_limits.using(max_step_rows=7):
        assert run("modif_join_where", right_ingredient="B", __right_df__=B, predicates=["pl.col('x') == pl.col('y')", "pl.col('x') < 2"]).height == 2


def test_the_combinations_are_counted_from_the_numbers_of_values():
    table = pl.LazyFrame({"s": ["a", "b", "c", None], "g": ["x", "y", "x", "y"]})
    with size_limits.using(max_step_rows=6):
        assert run("step_complete", table, columns=["s", "g"]).height == 7      # 6 combinations; the line with an empty value stays
    with size_limits.using(max_step_rows=5):
        with pytest.raises(TransformationError) as caught:
            run("step_complete", table, columns=["s", "g"])
    said = str(caught.value)
    assert "Completing the combinations (3 values of 's' x 2 values of 'g') would make 6 lines" in said and "at most 5 lines" in said


def test_an_empty_column_makes_no_combination():
    table = pl.LazyFrame({"s": ["a", "b"], "g": pl.Series([None, None], dtype=pl.String)})
    with size_limits.using(max_step_rows=1):
        assert run("step_complete", table, columns=["s", "g"]).height == 2


def test_a_table_that_already_has_all_combinations_does_not_grow():
    table = pl.LazyFrame({"s": ["a", "a", "b", "b"], "g": ["x", "y", "x", "y"]})
    with size_limits.using(max_step_rows=1):
        assert run("step_complete", table, columns=["s", "g"]).height == 4


def test_the_refusal_is_told_when_the_table_is_computed_as_any_failing_step():
    """It is an error of Polars too, so that the build looks for the step it came from."""
    table = pl.LazyFrame({"s": ["a", "b", "c"], "g": ["x", "y", "x"]})
    with size_limits.using(max_step_rows=5):
        plan = DataWrangler().run(table, [{"action": "step_complete", "columns": ["s", "g"]}])
        with pytest.raises(pl.exceptions.PolarsError) as caught:
            plan.collect()
    assert isinstance(caught.value, TransformationError) and str(caught.value).startswith("Completing the combinations")


PLANS = [("polars_join", {"right_ingredient": "B", "__right_df__": B, "on": ["k"], "how": "full", "maintain_order": "left_right"}),
         ("modif_join_where", {"right_ingredient": "B", "__right_df__": B, "predicates": ["pl.col('x') >= pl.col('y')"]}),
         ("step_complete", {"columns": ["k", "x"]}),
         ("polars_unpivot", {"on": ["x"], "index": ["k"]})]


@pytest.mark.parametrize("action, spec", PLANS, ids=[action for action, _ in PLANS])
def test_making_the_plan_reads_nothing(action, spec):
    """The lineage and the check of a recipe only ask a plan for its columns."""
    def boom(_):
        raise AssertionError("the data was read")
    lazy = A.map_batches(boom, schema={"k": pl.String, "x": pl.Int64})
    with size_limits.using(max_step_rows=1):
        get_action_function(action)(lazy, {"action": action, **spec}).collect_schema()


def test_explode_counts_the_elements_and_one_line_for_an_empty_list():
    table = pl.LazyFrame({"l": [[1, 2, 3], [], None, [4]]}, schema={"l": pl.List(pl.Int64)})
    assert "One line for each element of the column 'l'" in under_and_over(6, lambda: run("polars_explode", table, columns=["l"]))


def test_explode_of_an_array():
    table = pl.LazyFrame({"l": [[1, 2, 3], [4, 5, 6]]}, schema={"l": pl.Array(pl.Int64, 3)})
    under_and_over(6, lambda: run("polars_explode", table, columns=["l"]))


def test_unpivot_counts_each_line_once_for_each_column():
    table = pl.LazyFrame({"id": [1, 2], "a": [1, 2], "b": [3, 4], "c": [5, 6]})
    under_and_over(6, lambda: run("polars_unpivot", table, on=["a", "b", "c"], index=["id"]))
    under_and_over(6, lambda: run("polars_unpivot", table, index=["id"]))


def test_a_sample_with_replacement_that_asks_for_more_lines():
    under_and_over(20, lambda: run("polars_sample", n=20, seed=1, with_replacement=True))
    with size_limits.using(max_step_rows=11):
        with pytest.raises(TransformationError, match="would make 12 lines"):
            run("polars_sample", fraction=2.0, seed=1, with_replacement=True)


def test_a_changed_setting_changes_what_is_refused_and_no_result():
    before = join("inner")
    with size_limits.using(max_step_rows=math.prod([10, 2])):
        assert join("inner").equals(before)
