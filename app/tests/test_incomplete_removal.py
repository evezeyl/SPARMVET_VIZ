"""The two sentences "incomplete removal" beside the sample counts (D-1650; question 322): `app.modules.incomplete_removal`.

Made-up recipe: tables S (sample_id, val) and E (sample_id, gene) joined into J (left on sample_id); plots Ps reads S, Pe reads E, Pj reads J. A removal of S2 written at T1:J only.

What is proved:
- (a) the same condition would still remove rows at T1:S and T1:E (they feed Ps and Pe, which the step does not reach), named with rows and samples; absent when the places hold no match, when the
  decision was written at them, when the place does not hold the column, and when the place feeds only plots the step already reaches;
- (b) look-alike ids remain (" S2", "s2" after S2): listed, cut after a few; absent when nothing was removed, when nothing looks alike, when the id column is gone;
- the two are separate: one without the other.

Mutation index (each seen failing): MUTATION A1 `candidate_places` ignores the plot coverage (a place feeding only plots the step reaches is named); MUTATION A2 the step is applied with the opposite
condition (rows kept are counted as removed); MUTATION B1 `lookalikes_remaining` also counts ids that were never removed (any pair in a group); MUTATION B2 a removed id with a look-alike that was removed too is named.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_incomplete_removal.py -q
"""
from __future__ import annotations

import polars as pl

from utils.declared_plans import declared_plan_book
from utils.recipe_graph import build_graph
from app.modules.incomplete_removal import (
    MAX_PLACES_CHECKED, PLACES_LISTED, candidate_places, condition_elsewhere, elsewhere_sentence, lookalike_sentence, lookalikes_remaining)


def _schema(columns, keys=("sample_id",)):
    fields = {c: ({"type": "String", "is_entity_id": True} if c in keys else {"type": "String"}) for c in columns}
    return {"source": {"type": "local_tsv"}, "input_fields": fields, "tier1": {"steps": []}}


def _recipe(extra_plots=None, e_columns=("sample_id", "gene")):
    plots = {"Ps": "S", "Pe": "E", "Pj": "J", **(extra_plots or {})}
    return {"data_schemas": {"S": _schema(["sample_id", "val"]), "E": _schema(list(e_columns))},
            "joins": {"J": {"from": ["S", "E"], "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "E", "how": "left", "on": "sample_id"}]}}},
            "analysis_groups": {"g": {"ui_label": "G", "plots": {p: {"ui_label": p, "from": t, "mapping": {"x": "sample_id"}, "layers": [{"name": "plotnine_geom_col"}]} for p, t in plots.items()}}}}


IDS = ["S1", "S2", "S3"]


def _tables(s_ids=IDS, e_ids=IDS):
    return {"T1:S": pl.DataFrame({"sample_id": s_ids, "val": ["a"] * len(s_ids)}).lazy(),
            "T1:E": pl.DataFrame({"sample_id": e_ids, "gene": ["g"] * len(e_ids)}).lazy(),
            "T1:J": pl.DataFrame({"sample_id": [i for i in s_ids if i != "S2"], "val": "a", "gene": "g"}).lazy()}


def _step(column="sample_id", op="not_in", value=("S2",), node_id="d1", place="T1:J"):
    return {"id": node_id, "place": place, "node_type": "filter_row", "params": {"column": column, "op": op, "value": list(value), "na": "keep"}}


def _run(tables, nodes=None, written=("T1:J",), recipe=None):
    graph = build_graph(recipe or _recipe())
    plans = declared_plan_book(graph)
    return condition_elsewhere(graph, plans, nodes or [_step()], lambda gid: list(written), lambda place: tables[place], ["sample_id"])


# ---------------------------------------------------------------------------------------------------------------- (a)

def test_same_condition_still_matches_at_places_the_step_does_not_reach():
    got = _run(_tables())
    assert len(got) == 1
    assert {p.place: (p.rows, p.samples) for p in got[0].places} == {"T1:S": (1, 1), "T1:E": (1, 1)}
    text = elsewhere_sentence(got[0], lambda p: p)
    assert "sample_id" in text and "T1:S (1 row, 1 sample)" in text and "where no audit step is written" in text


def test_nothing_when_the_other_places_no_longer_hold_the_value():
    assert _run(_tables(["S1", "S3"], ["S1", "S3"])) == []


def test_nothing_when_the_decision_is_written_at_those_places_too():
    assert _run(_tables(), written=("T1:J", "T1:S", "T1:E")) == []


def test_a_place_that_feeds_only_plots_the_step_already_reaches_is_not_named():
    # written at T1:S and T1:J: T1:E feeds Pe (not reached): named; T1:S written. A recipe where E feeds only Pj: no plot reads E.
    recipe = _recipe()
    del recipe["analysis_groups"]["g"]["plots"]["Pe"]
    got = _run(_tables(), recipe=recipe)
    assert [p.place for p in got[0].places] == ["T1:S"]      # T1:E feeds only Pj, which the step reaches


def test_the_metadata_table_is_never_named_it_is_not_an_audit_place():
    recipe = _recipe(extra_plots={"Pm": "metadata_schema"})      # a plot reads the metadata, so only the rule "never a place" keeps it out
    recipe["metadata_schema"] = _schema(["sample_id", "year"])
    recipe["joins"]["J"]["from"] = ["S", "E", "metadata_schema"]
    recipe["joins"]["J"]["tier1"]["steps"].append({"action": "polars_join", "right_ingredient": "metadata_schema", "how": "left", "on": "sample_id"})
    graph = build_graph(recipe)
    names = [p for p, _ in candidate_places(graph, declared_plan_book(graph), ["T1:J"], "sample_id")]
    assert "T1:metadata_schema" not in names and "T1:S" in names


def test_candidate_places_need_the_column():
    graph = build_graph(_recipe(e_columns=("isolate", "gene")))     # E has no sample_id: the join cannot be on it, the recipe has no link to E
    plans = declared_plan_book(graph)
    names = [p for p, _ in candidate_places(graph, plans, ["T1:S"], "sample_id")]
    assert "T1:E" not in names


def test_opposite_direction_counts_only_removed_rows():
    # a keep condition (val = a, kept) that matches every row at S: nothing would be removed there
    nodes = [_step(column="val", op="eq", value=("a",))]
    tables = _tables()
    graph = build_graph(_recipe())
    plans = declared_plan_book(graph)
    got = condition_elsewhere(graph, plans, nodes, lambda g: ["T1:J"], lambda p: tables[p], ["sample_id"])
    assert got == []


def test_only_row_steps_and_each_decision_once():
    drop = {"id": "d2", "place": "T1:J", "node_type": "drop_column", "params": {"column": "gene"}}
    two_places = [_step(), _step(place="T1:J")]       # the same decision at two places: once
    got = _run(_tables(), nodes=[drop] + two_places)
    assert len(got) == 1


def test_place_without_entity_id_column_gives_rows_without_samples():
    tables = _tables()
    graph = build_graph(_recipe())
    plans = declared_plan_book(graph)
    got = condition_elsewhere(graph, plans, [_step()], lambda g: ["T1:J"], lambda p: tables[p], [])
    assert all(p.samples is None for p in got[0].places) and all(p.rows == 1 for p in got[0].places)
    assert "T1:S (1 row)" in elsewhere_sentence(got[0], lambda p: p)


def test_a_place_where_the_condition_does_not_fit_the_column_is_said_not_judged_and_never_clean():
    tables = _tables()
    tables["T1:E"] = pl.DataFrame({"sample_id": [1, 2, 3], "gene": ["g"] * 3}).lazy()      # a number there: "S2" cannot be read as one
    graph = build_graph(_recipe())
    got = condition_elsewhere(graph, declared_plan_book(graph), [_step()], lambda g: ["T1:J"], lambda p: tables[p], ["sample_id"])
    assert [p.place for p in got[0].places] == ["T1:S"] and got[0].unjudged == ("T1:E",)
    assert "Not judged" in elsewhere_sentence(got[0], lambda p: p)


def test_long_list_is_cut_after_a_few_places():
    from app.modules.incomplete_removal import ConditionElsewhere, StillThere
    item = ConditionElsewhere("d", "sample_id none of S2", tuple(StillThere(f"T1:X{i}", "sample_id", 1, 1) for i in range(PLACES_LISTED + 4)), True)
    text = elsewhere_sentence(item, lambda p: p)
    assert f"T1:X{PLACES_LISTED - 1}" in text and f"T1:X{PLACES_LISTED}" not in text and "and 4 more places" in text and f"Only the first {MAX_PLACES_CHECKED}" in text


# ---------------------------------------------------------------------------------------------------------------- (b)

def _ids(*values):
    return pl.DataFrame({"sample_id": list(values)}).lazy()


def test_lookalike_ids_remain_after_a_removal():
    got = lookalikes_remaining(_ids("S1", "S2", " S2", "s2", "S3"), _ids("S1", " S2", "s2", "S3"), ["sample_id"])
    assert dict(got.pairs) == {" S2": "S2", "s2": "S2"}
    text = lookalike_sentence(got)
    assert "look like one the audit removed" in text and "(like `S2`)" in text and "changes no id" in text and "should" not in text and "you" not in text.lower()


def test_none_when_nothing_looks_alike_or_nothing_was_removed():
    assert lookalikes_remaining(_ids("S1", "S2", "S3"), _ids("S1", "S3"), ["sample_id"]) is None
    assert lookalikes_remaining(_ids("S1", "S2"), _ids("S1", "S2"), ["sample_id"]) is None
    assert lookalikes_remaining(_ids("S1"), None, ["sample_id"]) is None


def test_none_without_id_column_or_when_it_is_gone():
    assert lookalikes_remaining(_ids("S2", "s2"), _ids("s2"), []) is None
    assert lookalikes_remaining(_ids("S2", "s2"), pl.DataFrame({"x": [1]}).lazy(), ["sample_id"]) is None


def test_ids_that_look_alike_each_other_but_not_a_removed_one_are_not_named():
    assert lookalikes_remaining(_ids("S1", "S2", "S9", "s9"), _ids("S1", "S9", "s9"), ["sample_id"]) is None


def test_a_lookalike_that_was_removed_too_is_not_named():
    assert lookalikes_remaining(_ids("S1", "S2", "s2"), _ids("S1"), ["sample_id"]) is None


def test_lookalike_list_is_cut_after_a_few():
    before = _ids("S2", "s2", "S2 ", " S2", "S2\u200b", "S3")
    got = lookalikes_remaining(before, _ids("s2", "S2 ", " S2", "S2\u200b", "S3"), ["sample_id"])
    assert len(got.pairs) == 4
    text = lookalike_sentence(got)
    assert "and 1 more" in text


def test_the_two_sentences_are_independent():
    # (a) true, (b) false: removed S2, no look-alike
    assert _run(_tables()) and lookalikes_remaining(_ids("S1", "S2", "S3"), _ids("S1", "S3"), ["sample_id"]) is None
    # (a) false, (b) true
    assert _run(_tables(["S1", "S3"], ["S1", "S3"])) == []
    assert lookalikes_remaining(_ids("S2", "s2"), _ids("s2"), ["sample_id"]) is not None
