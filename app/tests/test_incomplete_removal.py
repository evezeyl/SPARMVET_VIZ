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
    ACTION_SENTENCE, LIMIT_SENTENCE, MAX_PLACES_CHECKED, MAX_CONDITIONS_CHECKED, NOT_FIT, NOT_FOLLOWED, NOT_READ, OVER_CONDITIONS, OVER_PLACES, PLACES_LISTED, ConditionElsewhere, NotChecked,
    StillThere, candidate_places, condition_elsewhere, elsewhere_sentence, lookalike_sentence, lookalikes_remaining, note_of)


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
    assert "sample_id" in text and "T1:S (1 row, 1 sample)" in text and "no audit step" not in text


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
    names = [p for p, _ in candidate_places(graph, declared_plan_book(graph), [("T1:J", "sample_id")])[0]]
    assert "T1:metadata_schema" not in names and "T1:S" in names


def test_candidate_places_need_the_column():
    graph = build_graph(_recipe(e_columns=("isolate", "gene")))     # E has no sample_id: the join cannot be on it, the recipe has no link to E
    plans = declared_plan_book(graph)
    names = [p for p, _ in candidate_places(graph, plans, [("T1:S", "sample_id")])[0]]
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


# ---------------------------------------------------------------------------------------------------------------- not checked: silence is never "complete"

def _wide(n):
    """S joined with n other tables E0.., each read by its own plot: a removal written at T1:J leaves n+1 places to read."""
    names = [f"E{i}" for i in range(n)]
    schemas = {"S": _schema(["sample_id", "val"]), **{e: _schema(["sample_id", f"g_{e}"]) for e in names}}
    steps = [{"action": "polars_join", "right_ingredient": e, "how": "left", "on": "sample_id"} for e in names]
    plots = {"Pj": "J", "Ps": "S", **{f"P{e}": e for e in names}}
    return {"data_schemas": schemas, "joins": {"J": {"from": ["S", *names], "tier1": {"steps": steps}}},
            "analysis_groups": {"g": {"ui_label": "G", "plots": {p: {"ui_label": p, "from": t, "mapping": {"x": "sample_id"}, "layers": [{"name": "plotnine_geom_col"}]} for p, t in plots.items()}}}}


def _judge(tables, nodes=None, recipe=None, written=("T1:J",), **kw):
    graph = build_graph(recipe or _recipe())
    return condition_elsewhere(graph, declared_plan_book(graph), nodes or [_step()], lambda g: list(written), lambda p: tables[p], ["sample_id"], **kw)


def test_a_place_where_the_condition_does_not_fit_the_column_is_said_not_checked_and_never_clean():
    tables = _tables()
    tables["T1:E"] = pl.DataFrame({"sample_id": [1, 2, 3], "gene": ["g"] * 3}).lazy()      # a number there: "S2" cannot be read as one
    got = _judge(tables)
    assert [p.place for p in got[0].places] == ["T1:S"] and got[0].not_checked == (NotChecked("T1:E", NOT_FIT),)


def test_only_unchecked_places_and_nothing_found_still_says_so():
    tables = _tables(["S1", "S3"], ["S1", "S3"])
    tables["T1:E"] = pl.DataFrame({"sample_id": [1, 2, 3], "gene": ["g"] * 3}).lazy()
    note = note_of(_judge(tables), None, lambda p: p)
    assert note.sentences == ("1 place was not checked for the same condition, so rows may remain there.",)
    assert [items for _, items in note.listed] == [(f"T1:E: {NOT_FIT}",)]
    assert note.advice == (LIMIT_SENTENCE,)      # nothing was found: no instruction to act


class _Broken(RuntimeError):
    pass


def test_a_table_that_cannot_be_read_is_named_and_the_other_places_are_still_checked():
    tables = _tables()

    def table_of(place):
        if place == "T1:E":
            raise _Broken("cannot build")
        return tables[place]

    graph = build_graph(_recipe())
    got = condition_elsewhere(graph, declared_plan_book(graph), [_step()], lambda g: ["T1:J"], table_of, ["sample_id"], faults=(_Broken,))
    assert [p.place for p in got[0].places] == ["T1:S"] and got[0].not_checked == (NotChecked("T1:E", NOT_READ),)
    try:
        condition_elsewhere(graph, declared_plan_book(graph), [_step()], lambda g: ["T1:J"], table_of, ["sample_id"])
    except _Broken:
        pass
    else:
        raise AssertionError("a fault that is not expected must reach the caller")


def test_places_over_the_bound_are_named_as_not_checked():
    n = MAX_PLACES_CHECKED + 3
    recipe = _wide(n)
    frame = pl.DataFrame({"sample_id": IDS}).lazy()
    tables = {f"T1:{t}": frame for t in ["S", *[f"E{i}" for i in range(n)]]}
    got = _judge(tables, recipe=recipe)
    assert len(got[0].places) == MAX_PLACES_CHECKED
    assert [c.why for c in got[0].not_checked] == [OVER_PLACES] * 4
    note = note_of(got, None, lambda p: p)
    assert "4 places were not checked" in note.sentences[-1]
    assert [len(items) for _, items in note.listed] == [MAX_PLACES_CHECKED, 4]      # the full list: every place found and every place not checked


def test_conditions_over_the_bound_have_their_places_named_as_not_checked():
    nodes = [_step(node_id=f"d{i}", value=("S2", f"X{i}")) for i in range(MAX_CONDITIONS_CHECKED + 1)]
    got = _judge(_tables(), nodes=nodes)
    assert len(got) == MAX_CONDITIONS_CHECKED + 1
    assert got[-1].places == () and {c.why for c in got[-1].not_checked} == {OVER_CONDITIONS} and {c.place for c in got[-1].not_checked} == {"T1:S", "T1:E"}
    assert all(i.places for i in got[:-1])


def test_more_steps_than_the_bound_with_one_condition_are_one_condition_and_all_judged():
    got = _judge(_tables(), nodes=[_step(node_id=f"d{i}") for i in range(MAX_CONDITIONS_CHECKED + 3)])
    assert len(got) == 1 and not got[0].not_checked and {p.place for p in got[0].places} == {"T1:S", "T1:E"}


def _follow(recipe, tables, order, column_at=None):
    """The user writes the condition at T1:J and then at each place of `order`, one step each. A step removes the rows from the table of its place and of every table built from it (the audited
    tables). Returns the items of the note of the table T1:J after each step."""
    graph = build_graph(recipe)
    plans = declared_plan_book(graph)
    built_from = {"T1:J": [], "T1:S": ["T1:J"], **{p: ["T1:J"] for p in tables if p.startswith("T1:E")}}
    nodes, shown, out = [], dict(tables), []
    for number, place in enumerate(["T1:J", *order]):
        column = (column_at or {}).get(place, "sample_id")
        nodes.append(_step(node_id=f"d{number}", place=place, column=column))
        for table in [place, *built_from[place]]:
            names = shown[table].collect_schema().names()
            shown[table] = shown[table].filter(pl.col(column if column in names else "sample_id") != "S2")
        where = {n["id"]: [n["place"]] for n in nodes}
        reaching = [n for n in nodes if "T1:J" in [n["place"], *built_from[n["place"]]]]
        out.append(condition_elsewhere(graph, plans, reaching, where.__getitem__, shown.__getitem__, ["sample_id"], committed=nodes))
    return out


def test_following_the_advice_place_by_place_shrinks_the_note_until_it_is_gone():
    n = MAX_PLACES_CHECKED + 3
    names = [f"T1:E{i}" for i in range(n)]
    frame = pl.DataFrame({"sample_id": IDS}).lazy()
    tables = {p: frame for p in ["T1:J", "T1:S", *names]}
    states = _follow(_wide(n), tables, ["T1:S", *names])
    total = n + 1                                                 # T1:S and every T1:E
    for written, items in enumerate(states[:-1]):
        (item,) = items                                           # one condition, however many steps: one sentence, one list
        found = [p.place for p in item.places]
        unchecked = [p.place for p in item.not_checked]
        assert not set(found) & set(unchecked)
        assert len(found) + len(unchecked) == total - written     # every written place is done
        assert len(unchecked) == max(0, total - written - MAX_PLACES_CHECKED)
    assert states[-1] == []


def test_a_written_place_is_done_also_when_its_step_does_not_reach_the_table_shown():
    graph = build_graph(_wide(MAX_PLACES_CHECKED + 3))
    plans = declared_plan_book(graph)
    frame = pl.DataFrame({"sample_id": IDS}).lazy()
    last = f"T1:E{MAX_PLACES_CHECKED + 2}"
    nodes = [_step(node_id="a"), _step(node_id="b", place=last)]
    got = condition_elsewhere(graph, plans, nodes[:1], lambda g: [{"a": "T1:J", "b": last}[g]], lambda p: frame, ["sample_id"], committed=nodes)
    assert last not in [c.place for c in got[0].not_checked] + [p.place for p in got[0].places]


def test_two_conditions_count_each_unchecked_place_once():
    tables = _tables()
    tables["T1:E"] = pl.DataFrame({"sample_id": [1, 2, 3], "gene": ["g"] * 3}).lazy()
    got = _judge(tables, nodes=[_step(node_id="a"), _step(node_id="b", value=("S3",))])
    assert len(got) == 2 and [i.not_checked for i in got] == [(NotChecked("T1:E", NOT_FIT),)] * 2
    note = note_of(got, None, lambda p: p)
    assert "1 place was not checked" in note.sentences[-1] and len(set(note.sentences)) == len(note.sentences)


def test_a_place_the_walk_cannot_follow_the_column_to_is_named_not_checked():
    recipe = _recipe(extra_plots={"Pz": "Z", "Pk": "K"})
    recipe["data_schemas"]["Z"] = _schema(["sample_id", "z"])
    recipe["joins"]["K"] = {"from": ["S", "Z"], "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "Z", "how": "full", "on": "sample_id"}]}}
    tables = {**_tables(), "T1:K": _ids(*IDS)}
    got = _judge(tables, recipe=recipe)
    assert got[0].not_checked == (NotChecked("T1:K", NOT_FOLLOWED),)
    assert "not checked" in " ".join(note_of(got, None, lambda p: p).sentences)


def test_a_place_where_the_column_has_another_name_is_said_in_the_sentence():
    item = ConditionElsewhere("d", "c", (StillThere("T1:X", "isolate", 1, 1),), column="sample_id")
    assert "T1:X (1 row, 1 sample, column isolate there)" in note_of([item], None, lambda p: p).sentences[0]


def test_a_walk_that_cannot_run_is_said():
    got = _judge(_tables(), written=("T1:nowhere",))
    assert got[0].not_followed and not got[0].places
    assert "could not be checked" in note_of(got, None, lambda p: p).sentences[0]


def test_places_are_read_from_every_written_place_not_only_the_first():
    recipe = _recipe(extra_plots={"Pz": "Z", "Pz2": "Z2"})
    recipe["data_schemas"]["Z"] = _schema(["sample_id", "z"])          # a second independent graph
    recipe["data_schemas"]["Z2"] = _schema(["sample_id", "z2"])
    recipe["joins"]["K"] = {"from": ["Z", "Z2"], "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "Z2", "how": "left", "on": "sample_id"}]}}
    graph = build_graph(recipe)
    names = [p for p, _ in candidate_places(graph, declared_plan_book(graph), [("T1:J", "sample_id"), ("T1:Z", "sample_id")])[0]]
    assert "T1:Z2" in names and "T1:S" in names


# ---------------------------------------------------------------------------------------------------------------- the note

def test_three_places_named_full_list_only_when_it_adds_something():
    few = ConditionElsewhere("d", "c", tuple(StillThere(f"T1:X{i}", "sample_id", 1, 1) for i in range(PLACES_LISTED)), column="sample_id")
    assert note_of([few], None, lambda p: p).listed == ()
    many = ConditionElsewhere("d", "c", tuple(StillThere(f"T1:X{i}", "sample_id" if i else "isolate", 2, 1) for i in range(PLACES_LISTED + 4)), column="sample_id")
    note = note_of([many], None, lambda p: p)
    assert "and 4 more places" in note.sentences[0] and f"T1:X{PLACES_LISTED}" not in note.sentences[0]
    assert len(note.listed[0][1]) == PLACES_LISTED + 4 and "T1:X0 (2 rows, 1 sample, column isolate there)" == note.listed[0][1][0] and "column" not in note.listed[0][1][1]
    assert note.advice == (ACTION_SENTENCE, LIMIT_SENTENCE)
    assert "remove from all" not in " ".join(note.sentences + note.advice).lower()


def test_an_empty_note_is_false():
    assert not note_of([], None, lambda p: p)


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
