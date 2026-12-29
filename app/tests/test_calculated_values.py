"""Whether calculated values followed a removal: the pure part (`calculated_values`), on invented tables and recipe graphs. Above all the cases where a sentence may NOT be said.

# @deps
# consumes: app/modules/calculated_values.py, libs/utils/src/utils/table_keys.py (loaded_for_source_removal)
# @end_deps
"""
import polars as pl
import pytest

from app.modules import calculated_values as CV
from app.shared.engines import REGISTRY
from transformer import DataWrangler
from utils import engines
from utils.engines import DataEngineEntry
from utils.entity_words import EntityWords
from utils.recipe_graph import build_graph
from utils.table_keys import loaded_for_source_removal



def schema(*columns, ident="sample_id", steps=(), places=None):
    fields = {c: {"original_name": c, "type": "String", **({"is_entity_id": True} if c == ident else {})} for c in columns}
    return {"input_fields": fields, "tier1": {"steps": list(steps)}, **({"tier2": places} if places else {})}


def join(*ingredients, steps=()):
    return {"from": list(ingredients), "tier1": {"steps": list(steps) or [{"action": "polars_join", "right_ingredient": i, "on": ["sample_id"], "how": "left"} for i in ingredients[1:]]}}


def recipe(*, hits_steps=(), join_steps=(), count_steps=(), source="J"):
    group = {"action": "polars_group_by", "by": ["gene"], "named_aggs": {"n": "pl.len()"}}
    j = join("hits", "metadata_schema")
    j["tier1"]["steps"] += list(join_steps)
    j["tier2"] = {"counts": {"from": "J", "steps": [group, *count_steps]}}
    raw = {"data_engine": "python-polars",
           "data_schemas": {"hits": schema("sample_id", "gene", "identity", steps=hits_steps), "other": schema("isolate", "note", ident="isolate")},
           "metadata_schema": schema("sample_id", "country"), "joins": {"J": j},
           "analysis_groups": {"g": {"plots": {"p": {"from": source, "mapping": {"x": "gene"}}}}}}
    return raw, build_graph(raw)


def step(column, op, value, node_type="filter_row"):
    return {"node_type": node_type, "params": {"column": column, "op": op, "value": value, "na": "remove"}}


def removal(raw, graph, *steps, tables=None):
    """`tables`: the table of a place without and with the steps; the joined place holds two entities when a test says nothing else (a step on the id column reads it)."""
    ids = pl.LazyFrame({"sample_id": ["s1", "s2"]})
    held = {"T1:J": (ids, ids), **(tables or {})}
    return CV.source_removal(raw, graph, list(steps), lambda node: held[node])


# -- the comparison -------------------------------------------------------------------------------------------------------------------------------------
def frame(**columns):
    return pl.DataFrame(columns)


def test_equal_rows_in_another_order_and_with_another_last_bit_followed():
    audited = frame(gene=["a", "b"], share=[0.1 + 0.2, 1.0])
    reference = frame(gene=["b", "a"], share=[1.0, 0.3])
    assert CV.compare_figure(audited, reference, ["gene", "share"], {"share"}) == CV.Verdict(CV.FOLLOWED)


def test_a_value_that_differs_did_not_follow_and_only_the_calculated_column_is_named():
    verdict = CV.compare_figure(frame(gene=["a", "b"], n=[3, 1]), frame(gene=["a", "b"], n=[2, 1]), ["gene", "n"], {"n"})
    assert verdict == CV.Verdict(CV.NOT_FOLLOWED, columns=("n",))


def test_a_row_that_only_the_audited_table_holds_still_counts_what_was_removed():
    verdict = CV.compare_figure(frame(gene=["a", "b"], n=[1, 1]), frame(gene=["a"], n=[1]), ["gene", "n"], {"n"})
    assert verdict.state == CV.NOT_FOLLOWED


def test_the_same_row_twice_is_not_the_same_as_once():
    assert CV.compare_figure(frame(gene=["a", "a"]), frame(gene=["a"]), ["gene"]).state != CV.FOLLOWED


def test_a_difference_with_no_calculated_column_is_not_told_as_a_value_that_did_not_follow():
    verdict = CV.compare_figure(frame(gene=["a", "b"]), frame(gene=["a"]), ["gene"])
    assert verdict == CV.Verdict(CV.CANNOT_TELL, why=CV.NOT_SAME_ROWS)


def test_decimals_are_equal_within_what_another_order_of_adding_makes_and_whole_numbers_exactly():
    def of(a, b):
        return CV.compare_figure(frame(n=a), frame(n=b), ["n"], {"n"}).state
    assert of([1000000003.0], [1000000000.0]) == CV.NOT_FOLLOWED
    assert of([1e9 * (1 + 1e-14)], [1e9]) == CV.FOLLOWED
    assert of([10**17 + 1], [10**17]) == CV.NOT_FOLLOWED
    assert of([float("nan"), None], [None, float("nan")]) == CV.FOLLOWED
    assert of([float("nan")], [None]) == CV.NOT_FOLLOWED
    assert of([float("inf")], [1.0]) == CV.NOT_FOLLOWED
    assert CV.compare_figure(frame(n=pl.Series([0.1], dtype=pl.Float32) * 3), frame(n=pl.Series([0.3], dtype=pl.Float32)), ["n"], {"n"}).state == CV.FOLLOWED


def test_values_that_differ_only_in_the_last_digits_of_the_column_cannot_be_told():
    """A difference of two large numbers that cancel: nothing says whether it is the order of adding."""
    verdict = CV.compare_figure(frame(n=[1e-17, 1000.0]), frame(n=[0.0, 1000.0]), ["n"], {"n"})
    assert verdict == CV.Verdict(CV.CANNOT_TELL, why=CV.LAST_DIGITS)
    assert CV.same_rows(frame(n=[1e-17]), frame(n=[0.0]), set()) == CV.LAST_DIGITS


def test_the_tables_of_a_place_are_compared_without_the_calculated_columns():
    assert CV.same_rows(frame(gene=["a"], m=[3]), frame(gene=["a"], m=[2]), {"m"}) == ""
    assert CV.same_rows(frame(gene=["a"], m=[3]), frame(gene=["a"], m=[2]), set()) == CV.NOT_SAME_ROWS
    assert CV.same_rows(frame(gene=["a", "a"]), frame(gene=["a"]), set()) == CV.NOT_SAME_ROWS
    assert CV.same_rows(frame(gene=["a"]), frame(other=["a"]), set()) == CV.NOT_SAME_ROWS
    assert CV.same_rows(frame(m=[1, 2]), frame(m=[1]), {"m"}) == CV.NOT_SAME_ROWS


def test_rows_that_only_the_reference_holds_are_never_told_as_a_value_that_did_not_follow():
    verdict = CV.compare_figure(frame(gene=["a"]), frame(gene=["a", "b"]), ["gene"])
    assert verdict == CV.Verdict(CV.CANNOT_TELL, why=CV.NOT_SAME_ROWS)


def test_a_column_the_figure_does_not_show_is_not_compared():
    assert CV.compare_figure(frame(gene=["a"], hidden=[3]), frame(gene=["a"], hidden=[2]), ["gene"], {"hidden"}).state == CV.FOLLOWED


def test_no_column_in_common_cannot_be_told():
    assert CV.compare_figure(frame(a=[1]), frame(b=[1]), ["a"]).state == CV.CANNOT_TELL


def test_empty_values_and_lists_are_compared_too():
    table = frame(gene=[None, "a"], parts=[["x"], []])
    assert CV.compare_figure(table, table, ["gene", "parts"]).state == CV.FOLLOWED
    assert CV.compare_figure(table, frame(gene=[None, "a"], parts=[["y"], []]), ["gene", "parts"]).state != CV.FOLLOWED


def test_the_columns_of_a_figure_are_those_its_entry_names():
    entry = {"ui_label": "gene note", "mapping": {"x": "gene", "y": "n"}, "facet_by": "country", "figure_caption": "note"}
    assert CV.figure_columns(entry, ["country", "gene", "note", "n"]) == (["country", "gene", "n"], [])
    assert CV.figure_columns({}, ["a", "b"]) == ([], ["a", "b"])


def test_a_column_inside_an_expression_of_the_figure_is_compared_and_an_unreadable_one_leaves_the_others_unsure():
    names = ["x", "m", "xm", "other"]
    assert CV.figure_columns({"mapping": {"y": "x/m"}}, names) == (["x", "m"], [])
    assert CV.figure_columns({"layers": [{"name": "p", "params": {"mapping": {"label": "round(m-1)"}}}]}, names) == (["m"], [])
    assert CV.figure_columns({"mapping": {"x": "x"}, "facet_by": "~ other"}, names) == (["x", "other"], [])
    assert CV.figure_columns({"mapping": {"x": "x", "y": "m +* )"}}, names) == (["x"], ["m", "xm", "other"])


def test_a_word_of_the_plot_is_no_column_of_the_figure():
    names = ["g", "x", "count", "dodge"]
    assert CV.figure_columns({"mapping": {"x": "g", "y": "after_stat(count)", "fill": "after_scale(x)"}}, names) == (["g"], [])
    assert CV.figure_columns({"mapping": {"x": "g", "y": "stage(start='x', after_stat='count')"}}, names) == (["g", "x"], [])
    bar = {"name": "plotnine_geom_bar", "params": {"stat": "count", "position": "dodge", "geom": "x"}}
    assert CV.figure_columns({"mapping": {"x": "g"}, "layers": [bar, {"name": "plotnine_labs", "params": {"x": "count"}}]}, names) == (["g"], [])
    assert CV.figure_columns({"mapping": {"x": "g"}, "filters": [{"column": "count", "op": "gt", "value": 1}]}, names) == (["g", "count"], [])
    assert CV.figure_columns({"mapping": {"x": "g"}, "layers": [{"name": "p", "params": {"order_by": "count"}}]}, names) == (["g"], ["count"])


# -- which lines are taken out at the start -------------------------------------------------------------------------------------------------------------
def test_a_condition_on_the_id_column_takes_the_entities_out_of_every_table_that_names_them():
    raw, graph = recipe()
    out = removal(raw, graph, (step("sample_id", "ne", "s1"), "T1:J"))
    assert not out.why and out.entities and set(out.prepend) == {"hits", "metadata_schema"}
    assert out.prepend["hits"][0]["column"] == "sample_id"


def test_each_table_is_asked_by_the_name_it_gives_the_id_column():
    raw, graph = recipe()
    raw["joins"]["J"] = join("hits", "other")
    graph = build_graph({**raw, "analysis_groups": {}})
    out = removal(raw, graph, (step("sample_id", "ne", "s1"), "T1:J"))
    assert [c["column"] for c in out.prepend["other"]] == ["isolate"]


def test_a_column_of_the_base_table_takes_the_same_lines_out_of_that_table():
    raw, graph = recipe()
    out = removal(raw, graph, (step("gene", "ne", "a"), "T1:J"))
    assert not out.why and not out.entities and list(out.prepend) == ["hits"] and out.prepend["hits"][0]["value"] == "a"


def test_a_column_of_the_metadata_takes_the_entities_of_the_removed_lines_out_everywhere():
    raw, graph = recipe()
    meta = pl.LazyFrame({"sample_id": ["s1", "s2"], "country": ["NO", "SE"]})
    out = removal(raw, graph, (step("country", "ne", "NO"), "T1:J"), tables={"T1:metadata_schema": (meta, meta)})
    assert out.entities and out.prepend["hits"] == [{"action": "modif_filter", "column": "sample_id", "op": "not_in", "value": ["s1"], "na": "keep"}]


class EveryLineWrangler(DataWrangler):
    """A second data engine for the test: its conditions take out every line, so the result shows that it ran them."""

    def run(self, lf, wrangling_rules):
        return super().run(lf, wrangling_rules).head(0)


@pytest.mark.parametrize("name, edit, lost", [
    ("the tier 1 of the metadata", lambda raw: raw["metadata_schema"]["tier1"].update(data_engine="python-standin"), ["s1", "s2"]),
    ("the default of the recipe", lambda raw: raw.update(data_engine="python-standin"), ["s1", "s2"]),
    ("the tier 1 of another table", lambda raw: raw["data_schemas"]["hits"]["tier1"].update(data_engine="python-standin"), ["s2"]),
])
def test_the_conditions_on_the_metadata_are_run_by_the_engine_the_recipe_names_for_it(monkeypatch, name, edit, lost):
    monkeypatch.setitem(REGISTRY, "python-standin", DataEngineEntry(engine="python-standin", wrangler=EveryLineWrangler, assembler=REGISTRY["python-polars"].assembler))
    monkeypatch.setattr(engines, "ENGINES", {**engines.ENGINES, "data_engine": ("python-polars", "python-standin")})
    raw, graph = recipe()
    edit(raw)
    meta = pl.LazyFrame({"sample_id": ["s1", "s2"], "country": ["NO", "SE"]})
    out = removal(raw, graph, (step("country", "ne", "SE"), "T1:J"), tables={"T1:metadata_schema": (meta, meta)})
    assert out.prepend["hits"][0]["value"] == lost


@pytest.mark.parametrize("changed", [{"action": "polars_with_columns", "named_exprs": {"gene": "pl.col('gene').str.to_lowercase()"}},
                                     {"action": "polars_fill_null", "columns": ["gene"], "value": "x"},
                                     {"action": "polars_rename", "mapping": {"identity": "gene"}},
                                     {"action": "polars_with_columns", "named_exprs": ["pl.col('identity').alias('gene')"]}])
def test_a_column_that_a_step_writes_again_is_not_traced_to_the_file(changed):
    raw, graph = recipe(hits_steps=[changed])
    before = pl.LazyFrame({"sample_id": ["s1", "s1"], "gene": ["a", "b"]})
    out = removal(raw, graph, (step("gene", "ne", "a"), "T1:J"), tables={"T1:J": (before, before.filter(pl.col("gene") != "a"))})
    assert out.why == CV.NO_ORIGIN


def test_a_column_of_a_table_on_the_right_of_a_join_is_not_traced():
    raw, graph = recipe()
    raw["joins"]["J"] = join("metadata_schema", "hits")
    graph = build_graph({**raw, "analysis_groups": {}})
    lines = pl.LazyFrame({"sample_id": ["s1", "s1"], "gene": ["a", "b"]})
    out = removal(raw, graph, (step("gene", "ne", "a"), "T1:J"), tables={"T1:J": (lines, lines.filter(pl.col("gene") != "a"))})
    assert out.why == CV.NO_ORIGIN


def test_a_worked_out_value_counts_as_a_removal_of_entities_only_when_they_lose_every_line():
    raw, graph = recipe(join_steps=[{"action": "polars_with_columns", "named_exprs": {"kind": "pl.col('gene')"}}])
    before = pl.LazyFrame({"sample_id": ["s1", "s1", "s2"], "kind": ["a", "a", "b"]})
    all_lines = removal(raw, graph, (step("kind", "ne", "a"), "T1:J"), tables={"T1:J": (before, before.filter(pl.col("kind") != "a"))})
    assert not all_lines.why and all_lines.entities and all_lines.prepend["hits"][0]["value"] == ["s1"]
    part = pl.LazyFrame({"sample_id": ["s1", "s1", "s2"], "kind": ["a", "b", "b"]})
    some = removal(raw, graph, (step("kind", "ne", "a"), "T1:J"), tables={"T1:J": (part, part.filter(pl.col("kind") != "a"))})
    assert some.why == CV.NO_ORIGIN


def test_a_worked_out_value_at_a_table_with_no_id_cannot_be_traced():
    raw, graph = recipe()
    counts = pl.LazyFrame({"gene": ["a"], "n": [1]})
    assert removal(raw, graph, (step("n", "gt", 1), "T2:counts"), tables={"T2:counts": (counts, counts.filter(pl.col("n") > 1))}).why == CV.NO_ORIGIN


def test_a_column_drop_takes_no_line_out():
    raw, graph = recipe()
    out = removal(raw, graph, ({"node_type": "drop_column", "params": {"column": "gene"}}, "T1:J"))
    assert not out.why and not out.prepend


def test_has_a_value_is_taken_out_at_the_start_with_the_table_s_column():
    raw, graph = recipe()
    node = step("identity", "has_value", None)
    node["params"]["dtype"] = "Float64"
    out = removal(raw, graph, (node, "T1:J"))
    assert [s["action"] for s in out.prepend["hits"]] == ["polars_drop_nulls", "polars_drop_nans"]
    assert removal(raw, graph, (step("identity", "has_value", None), "T1:J")).why == CV.NO_ORIGIN, "a step that cannot be translated is told"


def test_only_steps_that_take_rows_out_can_be_run_before_a_recipe():
    original = type("L", (), {"raw": {"data_schemas": {"hits": schema("sample_id")}}})()
    with pytest.raises(ValueError, match="take rows out"):
        loaded_for_source_removal(original, {"hits": [{"action": "polars_with_columns", "named_exprs": {"a": "pl.lit(1)"}}]})
    with pytest.raises(ValueError, match="not a source table"):
        loaded_for_source_removal(original, {"J": []})


# -- when the two ways may choose other rows, and when a value can be worked out at all ----------------------------------------------------------------
def blocked(steps_before=(), steps_after=(), *, by_entity=True, column="gene", also_lines=False):
    raw, graph = recipe(hits_steps=steps_before, count_steps=steps_after)
    done = CV.SourceRemoval(entities=by_entity, columns={column}, lines={column} if also_lines or not by_entity else set())
    return CV.blocking_step(graph, ["T1:J"], done, ["sample_id"])


def test_a_step_that_keeps_some_rows_before_the_written_place_stops_the_measure():
    assert blocked([{"action": "polars_head", "n": 1}]) == CV.KEEPS_SOME
    assert blocked([{"action": "polars_sample", "n": 1, "seed": 1}]) == CV.KEEPS_SOME
    assert blocked([{"action": "polars_unique", "subset": ["gene"]}]) == CV.KEEPS_SOME


def test_a_unique_the_removal_cannot_cut_does_not_stop_it():
    assert blocked([{"action": "polars_unique", "subset": ["sample_id", "gene"]}]) == ""
    assert blocked([{"action": "polars_unique", "subset": ["gene", "identity"]}], by_entity=False) == ""
    assert blocked([{"action": "polars_unique", "subset": ["sample_id", "identity"]}], by_entity=False) == CV.KEEPS_SOME


def test_an_entity_step_and_a_line_step_need_a_unique_that_neither_can_cut():
    assert blocked([{"action": "polars_unique", "subset": ["sample_id"]}], also_lines=True) == CV.KEEPS_SOME
    assert blocked([{"action": "polars_unique", "subset": ["sample_id", "gene"]}], also_lines=True) == ""
    assert blocked([{"action": "polars_unique"}], by_entity=False) == CV.KEEPS_SOME


def test_a_step_that_keeps_some_rows_after_the_written_place_does_not_matter():
    assert blocked(steps_after=[{"action": "polars_head", "n": 1}]) == ""


def test_a_value_can_be_worked_out_only_where_a_step_reads_other_rows():
    plain, graph = recipe(hits_steps=[{"action": "polars_drop_nulls", "subset": ["gene"]}, {"action": "polars_unique", "subset": ["sample_id"]}])
    assert not CV.can_calculate(graph, "P:p")
    raw, graph = recipe(source="counts")
    assert CV.can_calculate(graph, "P:p")


def test_worked_out_after_needs_an_aggregation_after_the_written_place():
    raw, graph = recipe(source="counts")
    assert CV.worked_out_after(graph, "P:p", ["T1:J"])
    assert not CV.worked_out_after(graph, "P:p", ["T2:counts"])
    raw, graph = recipe()
    assert not CV.worked_out_after(graph, "P:p", ["T1:J"])


def test_the_calculated_columns_are_those_worked_out_over_rows_and_made_from_them():
    raw, graph = recipe(source="counts", count_steps=[{"action": "polars_with_columns", "named_exprs": {"text": "pl.format('{}', pl.col('n'))", "low": "pl.col('gene')"}}])
    assert CV.calculated_columns(graph, "P:p") == {"n", "text"}


# -- a column drop, and the sentences --------------------------------------------------------------------------------------------------------------------
def drop(column):
    return {"node_type": "drop_column", "params": {"column": column}}


@pytest.mark.parametrize("computed, said", [
    ({"action": "polars_with_columns", "named_exprs": {"m": "pl.col('identity').mean()"}}, True),
    ({"action": "polars_with_columns", "named_exprs": {"twice": "pl.col('identity') * 2"}}, True),
    ({"action": "polars_group_by", "by": ["identity"], "named_aggs": {"n": "pl.len()"}}, True),
    ({"action": "polars_with_columns", "named_exprs": {"identity": "pl.col('identity').round(1)"}}, False),
    ({"action": "polars_drop_nulls", "subset": ["identity"]}, False),
])
def test_a_drop_is_told_only_when_the_recipe_works_something_out_from_the_column(computed, said):
    raw, graph = recipe(hits_steps=[computed])
    assert CV.dropped_line(graph, [(drop("identity"), "T1:J")], "P:p") == (CV.DROPPED_LINE if said else None)
    assert CV.dropped_line(graph, [(drop("gene"), "T1:J")], "P:p") is None


def test_a_drop_says_nothing_at_a_figure_that_is_not_built_from_its_place_or_for_a_value_worked_out_after():
    raw, graph = recipe(count_steps=[{"action": "polars_with_columns", "named_exprs": {"low": "pl.col('gene').min()"}}])
    assert CV.dropped_line(graph, [(drop("gene"), "T2:counts")], "P:p") is None
    raw, graph = recipe(source="counts")
    assert CV.dropped_line(graph, [(drop("gene"), "T1:J")], "P:p") is None, "the group count comes after the place"


def test_one_sentence_for_each_case_and_none_when_there_is_nothing_to_say():
    assert CV.sentence(CV.Verdict(CV.NOT_FOLLOWED, columns=("n",))).startswith("Calculated values in this figure did not follow your audit steps (n):")
    assert CV.sentence(CV.Verdict(CV.CANNOT_TELL, why=CV.KEEPS_SOME)).endswith(f"followed your audit steps: {CV.KEEPS_SOME}.")
    assert CV.sentence(CV.Verdict(CV.FOLLOWED)) is None
    assert CV.sentence(CV.Verdict(CV.FOLLOWED, after=True)) == "The values the recipe works out after your audit steps are worked out from what is left."
    assert CV.sentence(CV.Verdict(CV.NOTHING)) is None


def test_a_column_that_two_tables_of_the_join_hold_is_not_traced_to_one_of_them():
    raw, graph = recipe()
    raw["data_schemas"]["hits"] = schema("sample_id", "gene")
    raw["data_schemas"]["second"] = schema("sample_id", "gene")
    raw["joins"]["J"] = join("hits", "second")
    graph = build_graph({**raw, "analysis_groups": {}})
    lines = pl.LazyFrame({"sample_id": ["s1", "s1"], "gene": ["a", "b"]})
    out = removal(raw, graph, (step("gene", "ne", "a"), "T1:J"), tables={"T1:J": (lines, lines.filter(pl.col("gene") != "a"))})
    assert out.why == CV.NO_ORIGIN


def test_the_line_of_an_entity_removed_at_one_table_uses_the_words_of_the_recipe():
    said = CV.sentence(CV.Verdict(CV.NOT_FOLLOWED, columns=("n",), one_table=1), EntityWords("isolate", "isolates"))
    assert said == "Calculated values in this figure still count an isolate you removed at one table (n). If you removed only its lines of that table, this can be right."
    said = CV.sentence(CV.Verdict(CV.NOT_FOLLOWED, columns=("n", "m"), one_table=CV.SEVERAL), EntityWords("farm", "farms"))
    assert said == ("Calculated values in this figure still count at least one of the farms you removed at one table (n, m). "
                    "If you removed only their lines of that table, this can be right.")
