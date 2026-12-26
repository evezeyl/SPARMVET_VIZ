"""The note "incomplete removal" beside the sample counts (D-1650; questions 322, 367, 368 and 412): `app.modules.incomplete_removal`.

Made-up recipe: tables S (sample_id, val) and E (sample_id, gene) joined into J (left on sample_id); plots Ps reads S, Pe reads E, Pj reads J. `Sim` computes every table itself from the committed
steps (a step filters the table of its place and everything built from it), so that what the note says is compared with what the figures really hold.

What is proved:
- (a) per figure: holds (rows, samples, rows with no value apart), clean, or cannot be checked (no column, not followed, does not fit, not read, over the bound); never clean when it was not checked;
- the earliest places to act; one condition once; the bounds are said and no end line is written for figures a bound left out;
- the property that failed before: on the demo, in nine orders of following the advice, after every step the note says a figure holds rows if and only if its table holds them, and the end
  line appears only when none does;
- (c) look-alike ids remain.

Mutations that a test must see (each was made once and seen failing): see the report of the round.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_incomplete_removal.py -q
"""
from __future__ import annotations

import random
from dataclasses import replace

import polars as pl
import pytest

from utils.entity_words import EntityWords
from utils.declared_plans import declared_plan_book
from utils.recipe_graph import build_graph
from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules import audit_readers
from app.modules.audit_places import effective_place
from app.modules.incomplete_removal import (
    _removes_one_value,
    HOW_SENTENCE, LIMIT_SENTENCE, MAX_CONDITIONS_CHECKED, MAX_FIGURES_CHECKED, NAMED, FIGURES_NAMED, NOT_FIT, NOT_FOLLOWED, NOT_READ, OVER_FIGURES, PLACES_NAMED, RIGHT_SENTENCE, START_HEADING, Block, Condition, Figure, FigureRows, Part, NotChecked,
    check_conditions, lookalike_sentence, lookalikes_remaining, no_column, note_of, storable)
from app.tests.demo_data_files import demo_sample
from app.tests.test_audit_view import RECIPE_ID, World

IDS = ["S1", "S2", "S3"]
END = "No checked figure holds rows this step removes"


SAMPLE = EntityWords("sample", "samples")      # these recipes count samples; the app takes the word from the recipe (`utils.entity_words`)


def _full(note):
    """Everything "All places" says."""
    return " ".join(head + " " + " ".join(map(str, items)) for head, items in note.listed)


def _lines(note):
    """The lines of each box of the note, as shown."""
    return [b.text() for b in note.blocks]


def _text(note):
    return " ".join(" ".join(b) for b in _lines(note))


def _schema(columns, keys=("sample_id",)):
    fields = {c: ({"type": "String", "is_entity_id": True} if c in keys else {"type": "String"}) for c in columns}
    return {"source": {"type": "local_tsv"}, "input_fields": fields, "tier1": {"steps": []}}


def _plot(table, p):
    return {"ui_label": p, "from": table, "mapping": {"x": "sample_id"}, "layers": [{"name": "plotnine_geom_col"}]}


def _recipe(plots=None, j_steps=()):
    plots = plots or {"Ps": "S", "Pe": "E", "Pj": "J"}
    join = {"action": "polars_join", "right_ingredient": "E", "how": "left", "on": "sample_id"}
    return {"data_schemas": {"S": _schema(["sample_id", "val"]), "E": _schema(["sample_id", "gene"])},
            "joins": {"J": {"from": ["S", "E"], "tier1": {"steps": [join, *j_steps]}}},
            "analysis_groups": {"g": {"ui_label": "G", "plots": {p: _plot(t, p) for p, t in plots.items()}}}}


def _step(column="sample_id", op="not_in", value=("S2",), node_id="d1", place="T1:J", na="keep", node_type="filter_row"):
    return {"id": node_id, "place": place, "node_type": node_type, "params": {"column": column, "op": op, "value": list(value), "na": na}}


class Sim:
    """The tables of a recipe after the committed steps, computed here and not by the module under test."""

    def __init__(self, recipe=None, s=None, e=None, rename=None):
        self.recipe = recipe or _recipe()
        self.graph = build_graph(self.recipe)
        self.plans = declared_plan_book(self.graph)
        self.s = s if s is not None else pl.DataFrame({"sample_id": IDS, "val": ["a"] * len(IDS)})
        self.e = e if e is not None else pl.DataFrame({"sample_id": IDS, "gene": ["g"] * len(IDS)})
        self.rename = rename or {}

    def _cut(self, frame, place, nodes):
        for n in nodes:
            if n["place"] == place and n["node_type"] == "filter_row":
                params = n["params"]
                column = params["column"] if params["column"] in frame.columns else self.rename.get(params["column"], params["column"])
                gone = pl.col(column).is_in(params["value"])
                if params["op"] == "not_in":
                    keep = ~gone
                    keep = keep | pl.col(column).is_null() if params["na"] == "keep" else keep & pl.col(column).is_not_null()
                else:
                    raise AssertionError(params["op"])
                frame = frame.filter(keep)
        return frame

    def table(self, place, nodes):
        if place == "T1:S":
            return self._cut(self.s, place, nodes)
        if place == "T1:E":
            return self._cut(self.e, place, nodes)
        if place != "T1:J":
            return pl.DataFrame({"other": ["x"]})      # any other table of a test recipe: it has none of the columns
        joined = self.table("T1:S", nodes).join(self.table("T1:E", nodes), on="sample_id", how="left")
        if self.rename:
            joined = joined.rename(self.rename)
        return self._cut(joined, place, nodes)

    def figure(self, plot, nodes):
        return self.table(self.graph.plot_from(plot), nodes)

    def check(self, nodes, figure=None, place=None, faults=(), **kw):
        where = {n["id"]: [n["place"]] for n in nodes}
        return check_conditions(self.graph, self.plans, nodes, lambda i: where.get(i, []), figure or (lambda p: self.figure(p, nodes).lazy()),
                                place or (lambda n: self.table(n, nodes).lazy()), ["sample_id"], faults=faults, **kw)


def _note(conditions):
    return note_of(conditions, None, lambda p: p, lambda p: p, entity=SAMPLE)


def _held(condition):
    return {f.plot: (f.rows, f.samples, f.empty) for f in condition.holds}


# ---------------------------------------------------------------------------------------------------------------- (a) the figures

def test_the_figures_that_still_hold_the_rows_are_named_and_the_earliest_places():
    (got,) = Sim().check([_step()])
    assert _held(got) == {"Ps": (1, 1, 0), "Pe": (1, 1, 0)} and got.clean == 1 and not got.not_checked
    assert got.places == ("T1:S", "T1:E") and got.no_place == ()
    note = _note([got])
    assert note.blocks == (Block((Part("Removed sample still in 2 figures", (RIGHT_SENTENCE,)), Part(START_HEADING, places=("T1:S", "T1:E")))),)
    full = dict(note.listed)
    assert full["Condition"] == (got.words,) and tuple(map(str, full["Figures that still hold rows"])) == ("Ps (1 row of 1 sample)", "Pe (1 row of 1 sample)")
    assert full["Where to remove them"] == ("T1:S", "T1:E") and full["How"] == (HOW_SENTENCE,) and full["What this note does not check"] == (LIMIT_SENTENCE,)
    assert got.words not in _text(note) and LIMIT_SENTENCE not in _text(note) and "Ps" not in _text(note)


def test_the_end_line_appears_when_every_figure_is_clean_and_the_note_does_not_disappear():
    note = _note(Sim().check([_step(), _step(node_id="b", place="T1:S"), _step(node_id="c", place="T1:E")]))
    assert _lines(note) == [(f"{END}.",)]
    assert dict(note.listed)["What this note does not check"] == (LIMIT_SENTENCE,)


def test_following_the_advice_one_place_at_a_time_holds_exactly_what_the_tables_hold():
    for first, second in (("T1:S", "T1:E"), ("T1:E", "T1:S")):
        nodes = [_step(), _step(node_id="b", place=first)]
        (got,) = Sim().check(nodes)
        assert set(_held(got)) == {"Ps" if second == "T1:S" else "Pe"} and got.places == (second,)


def test_the_earliest_place_is_named_not_the_join_built_from_it():
    sim = Sim(_recipe({"Pj": "J"}))
    (got,) = sim.check([_step(place="T1:E")])          # S still holds S2: the join holds it through S alone
    assert set(_held(got)) == {"Pj"} and got.places == ("T1:S",)


def test_a_figure_fed_by_two_tables_of_which_one_is_cleaned_holds_what_the_other_gives():
    sim = Sim(_recipe({"Pj": "J"}))
    (got,) = sim.check([_step(place="T1:S")])          # the left join loses the line with the sample: the figure is clean
    assert got.holds == () and got.clean == 1
    (got,) = sim.check([_step(place="T1:E")])
    assert _held(got) == {"Pj": (1, 1, 0)}


def test_rows_with_no_value_are_counted_apart_and_said():
    s = pl.DataFrame({"sample_id": IDS, "val": [None, "a", "zz"]})
    (got,) = Sim(_recipe({"Ps": "S"}), s=s).check([_step(column="val", value=("zz",), na="remove")])
    assert _held(got) == {"Ps": (2, 2, 1)}
    assert "2 rows of 2 samples, 1 with no value in val" in _full(_note([got]))
    only = pl.DataFrame({"sample_id": IDS, "val": [None, "a", "a"]})
    (got,) = Sim(_recipe({"Ps": "S"}), s=only).check([_step(column="val", value=("zz",), na="remove")])
    assert _held(got) == {"Ps": (1, 1, 1)} and "all with no value in val" in _full(_note([got]))
    (got,) = Sim(_recipe({"Ps": "S"}), s=only).check([_step(column="val", value=("zz",), na="keep")])
    assert got.holds == () and got.clean == 1


def test_rows_of_a_sample_that_keeps_other_rows_still_count_that_sample():
    s = pl.DataFrame({"sample_id": ["S1", "S2", "S2"], "val": ["a", "x", "a"]})
    (got,) = Sim(_recipe({"Ps": "S"}), s=s).check([_step(column="val", value=("x",))])
    assert _held(got) == {"Ps": (1, 1, 0)}


def test_a_figure_without_the_column_is_judged_from_the_nearest_table_that_has_it():
    recipe = _recipe({"Pj": "J", "Pe": "E"}, j_steps=[{"action": "polars_drop", "columns": ["val"]}])
    sim = Sim(recipe)
    sim.table = lambda place, nodes, real=sim.table: real(place, nodes).drop("val") if place == "T1:J" else real(place, nodes)
    (got,) = sim.check([_step(column="val", value=("a",), place="T1:S")])
    assert got.totals_clean == ("Pj",) and got.unknown == ("Pe",) and got.counted == () and got.not_checked == ()      # Pe: no table on its path has the column
    assert got.clean == 0 and got.holds == ()
    text = _text(_note([got]))
    assert "1 figure shows totals: the app cannot tell if the removed rows are counted in it." in text and "1 figure with totals does not count the removed rows." in text


def test_a_column_that_an_audit_step_removed_from_the_figure_is_judged_from_the_table_before():
    sim = Sim()
    (got,) = sim.check([_step()], figure=lambda p: sim.figure(p, []).drop("sample_id").lazy() if p == "Ps" else sim.figure(p, []).lazy())
    assert got.counted == ("Ps",) and "Ps" not in _held(got)
    assert "may still be counted in 1 figure" in _text(_note([got]))


def _counts_recipe(j_steps=(), plots=None):
    """S and E joined into J; two named tier 2 tables of J that keep the sample id, and a count by country of each (tier 3)."""
    recipe = _recipe(plots or {"Pa": "ca", "Pb": "cb"}, j_steps=j_steps)
    recipe["data_schemas"]["S"] = _schema(["sample_id", "country"])
    keep = [{"action": "polars_select", "exprs": ["sample_id", "country"]}]
    count = [{"action": "polars_group_by", "by": ["country"], "maintain_order": True, "named_aggs": {"n": "pl.len()"}}]
    recipe["joins"]["J"]["tier2"] = {n: {"ui_label": n, "from": "J", "steps": keep} for n in ("a", "b")}
    recipe["joins"]["J"]["tier3"] = {f"c{n}": {"ui_label": f"c{n}", "from": n, "steps": count} for n in ("a", "b")}
    return recipe


class Counts(Sim):
    """`Sim` with the two branches and their counts computed here."""

    def __init__(self):
        super().__init__(_counts_recipe(), s=pl.DataFrame({"sample_id": IDS, "country": ["x", "x", "y"]}))

    def table(self, place, nodes):
        if place in ("T2:a", "T2:b"):
            return self._cut(super().table("T1:J", nodes).select("sample_id", "country"), place, nodes)
        if place in ("T3:ca", "T3:cb"):
            return self.table(f"T2:{place[-1]}", nodes).group_by("country", maintain_order=True).agg(pl.len().alias("n"))
        return super().table(place, nodes)


def _counted_samples(sim, plot, nodes):
    return int(sim.figure(plot, nodes)["n"].sum())


def test_a_count_of_the_other_branch_still_includes_the_sample_and_the_note_says_so():
    sim = Counts()
    nodes = [_step(place="T2:a")]
    assert _counted_samples(sim, "Pa", nodes) == 2 and _counted_samples(sim, "Pb", nodes) == 3      # the count itself: S2 is still counted in b
    (got,) = sim.check(nodes)
    assert got.counted == ("Pb",) and got.totals_clean == ("Pa",) and got.unknown == () and got.holds == () and got.not_checked == ()
    assert got.places and set(got.places) <= {"T1:S", "T1:E", "T1:J", "T2:b"}
    text = _text(_note([got]))
    assert "may still be counted in 1 figure" in text and "1 figure with totals does not count the removed sample." in text and END not in text


def test_a_step_above_both_branches_leaves_no_count_with_the_sample():
    sim = Counts()
    nodes = [_step(place="T1:J")]
    assert _counted_samples(sim, "Pa", nodes) == 2 and _counted_samples(sim, "Pb", nodes) == 2
    (got,) = sim.check(nodes)
    assert got.counted == () and got.unknown == () and got.totals_clean == ("Pa", "Pb")
    assert END in _text(_note([got]))


def test_a_count_made_inside_a_join_is_told_as_not_known_when_its_tables_differ():
    recipe = _recipe({"Pj": "J"}, j_steps=[{"action": "polars_group_by", "by": ["val"], "maintain_order": True, "named_aggs": {"n": "pl.len()"}}])
    sim = Sim(recipe)
    counted = pl.DataFrame({"val": ["a"], "n": [3]}).lazy()

    def check(nodes):
        place = lambda n: counted if n == "T1:J" else sim.table(n, nodes).lazy()
        return sim.check(nodes, figure=lambda p: counted, place=place)[0]

    got = check([_step(place="T1:E")])          # S still holds S2, E does not
    assert got.unknown == ("Pj",) and got.counted == () and got.totals_clean == ()
    got = check([_step(place="T1:E"), _step(node_id="b", place="T1:S")])
    assert got.unknown == () and got.totals_clean == ("Pj",)


def test_a_count_from_a_table_that_cannot_be_read_is_not_said_to_be_clean():
    sim = Counts()

    class Broken(RuntimeError):
        pass

    def place(node):
        if node == "T2:b":
            raise Broken(node)
        return sim.table(node, [_step(place="T1:J")]).lazy()

    (got,) = sim.check([_step(place="T1:J")], place=place, faults=(Broken,))
    assert got.unknown == ("Pb",) and got.totals_clean == ("Pa",)
    numbers = lambda n: pl.DataFrame({"sample_id": [1, 2]}).lazy() if n == "T2:b" else sim.table(n, [_step(place="T1:J")]).lazy()      # "S2" cannot be read as a number
    (got,) = sim.check([_step(place="T1:J")], place=numbers)
    assert got.unknown == ("Pb",) and got.totals_clean == ("Pa",)


# ------------------------------------------------------------- a total and a join: the side the rows come from must have the column before "does not count them" is said

_BY_GENE = {"action": "polars_group_by", "by": ["gene"], "maintain_order": True, "named_aggs": {"n": "pl.len()"}}


class Joined(Sim):
    """E joined with S (`first` is the base, `how` the kind of join), counted by gene inside the join (`group`) or in a named tier 2 table. `val` is a column of S alone, S2 the sample with "z"."""

    def __init__(self, first="E", how="left", group=True):
        recipe = _recipe({"Pj": "J" if group else "g"})
        second = "S" if first == "E" else "E"
        join = {"action": "polars_join", "right_ingredient": second, "how": how, "on": "sample_id"}
        if how is None:
            del join["how"]
        recipe["joins"]["J"] = {"from": [first, second], "tier1": {"steps": [join, *([_BY_GENE] if group else [])]}}
        if not group:
            recipe["joins"]["J"]["tier2"] = {"g": {"ui_label": "g", "from": "J", "steps": [_BY_GENE]}}
        super().__init__(recipe, s=pl.DataFrame({"sample_id": IDS, "val": ["a", "z", "a"]}))
        self.first, self.second, self.how, self.group = first, second, how, group

    def table(self, place, nodes):
        if place in ("T1:S", "T1:E"):
            return super().table(place, nodes)
        if place == "T2:g":
            return self._cut(self.table("T1:J", nodes).group_by("gene", maintain_order=True).agg(pl.len().alias("n")), place, nodes)
        joined = self.table(f"T1:{self.first}", nodes).join(self.table(f"T1:{self.second}", nodes), on="sample_id", how=self.how or "inner")
        if self.group:
            joined = joined.group_by("gene", maintain_order=True).agg(pl.len().alias("n"))
        return self._cut(joined, place, nodes)


def _without_z(place="T1:S"):
    return [_step(column="val", value=("z",), place=place)]


@pytest.mark.parametrize("group", [True, False])
def test_a_total_of_rows_from_a_side_without_the_column_is_not_said_to_leave_the_removed_rows_out(group):
    sim = Joined(group=group)
    assert int(sim.figure("Pj", _without_z())["n"].sum()) == 3          # the count itself: the row of E that belongs to S2 is still counted
    (got,) = sim.check(_without_z())
    assert got.totals_clean == () and got.unknown == ("Pj",) and got.counted == ()
    assert "does not count" not in _text(_note([got]))


@pytest.mark.parametrize("first", ["E", "S"])      # S first: the base has the column, so only the other side of the join can stop a total from being clean
@pytest.mark.parametrize("how", [None, "inner", "full"])      # None: the step has no `how`, which is an inner join
def test_a_join_whose_two_sides_both_bring_rows_needs_the_column_on_both(how, first):
    (got,) = Joined(first=first, how=how).check(_without_z())
    assert got.totals_clean == () and got.unknown == ("Pj",)


@pytest.mark.parametrize("first, how", [("S", "left"), ("E", "right")])
def test_a_side_that_only_adds_columns_does_not_stop_a_total_from_being_clean(first, how):
    sim = Joined(first=first, how=how)
    assert int(sim.figure("Pj", _without_z())["n"].sum()) == 2
    (got,) = sim.check(_without_z())
    assert got.totals_clean == ("Pj",) and got.unknown == ()


def test_a_step_written_at_the_join_leaves_its_totals_without_the_rows():
    sim = Joined(group=False)
    assert int(sim.figure("Pj", _without_z("T1:J"))["n"].sum()) == 2
    (got,) = sim.check(_without_z("T1:J"))
    assert got.totals_clean == ("Pj",) and got.unknown == ()


def test_an_answer_that_comes_from_a_read_fault_is_not_one_to_keep():
    sim = Counts()

    class Broken(RuntimeError):
        pass

    nodes = [_step(place="T1:J")]

    def place(node):
        if node == "T2:b":
            raise Broken(node)
        return sim.table(node, nodes).lazy()

    assert storable(sim.check(nodes, faults=(Broken,)))
    assert not storable(sim.check(nodes, place=place, faults=(Broken,)))

    def figure(plot):
        raise Broken(plot)

    assert not storable(sim.check(nodes, figure=figure, faults=(Broken,)))


def test_a_renamed_column_is_followed_by_the_lineage_and_said():
    recipe = _recipe({"Ps": "S", "Pj": "J"}, j_steps=[{"action": "polars_rename", "mapping": {"val": "value2"}}])
    sim = Sim(recipe, rename={"val": "value2"})
    (got,) = sim.check([_step(column="value2", value=("a",), place="T1:J")])      # written after the rename: the figure of S holds it under its first name
    assert got.holds == (FigureRows("Ps", "val", 3, 3, 0),) and got.places == ("T1:S",) and got.clean == 1
    assert "column val there" in _full(_note([got]))


def test_a_column_of_the_same_name_that_is_not_linked_is_not_followed_by_name():
    recipe = _recipe({"Ps": "S", "Pz": "Z"})
    recipe["data_schemas"]["Z"] = _schema(["sample_id", "val"], keys=())
    sim = Sim(recipe)
    (got,) = sim.check([_step(column="val", value=("a",), place="T1:S")], figure=lambda p: sim.s.lazy())
    assert NotChecked("Pz", NOT_FOLLOWED, "val") in got.not_checked and "Pz" not in _held(got)


def test_a_condition_that_does_not_fit_and_a_table_that_cannot_be_read_are_said():
    sim = Sim()

    class Broken(RuntimeError):
        pass

    def figure(plot):
        if plot == "Pe":
            raise Broken("cannot build")
        if plot == "Ps":
            return pl.DataFrame({"sample_id": [1, 2, 3]}).lazy()      # a number there: "S2" cannot be read as one
        return sim.figure(plot, []).lazy()

    (got,) = sim.check([_step()], figure=figure, faults=(Broken,))
    assert {n.plot: n.why for n in got.not_checked} == {"Ps": NOT_FIT, "Pe": NOT_READ}
    text = _text(_note([got]))
    assert f"1 figure not checked, {NOT_FIT}: Ps" in text and f"1 figure not checked, {NOT_READ}: Pe" in text
    assert "nothing to do" not in text      # a table that was not read is never said to have no such column
    with pytest.raises(Broken):
        sim.check([_step()], figure=figure)


def test_a_place_whose_table_cannot_be_read_is_not_offered_and_the_figure_says_it_has_none():
    sim = Sim(_recipe({"Ps": "S"}))

    class Broken(RuntimeError):
        pass

    def place(node):
        raise Broken(node)

    (got,) = sim.check([_step()], place=place, faults=(Broken,))
    assert got.places == () and got.no_place == ("Ps",)
    assert "No place to add the condition was found for 1 figure." in _text(_note([got]))
    assert dict(_note([got]).listed)["No place to add the condition was found for"] == (Figure("Ps", "Ps"),)


def test_the_metadata_table_is_never_a_place_to_act():
    recipe = _recipe({"Pm": "metadata_schema"})
    recipe["metadata_schema"] = _schema(["sample_id", "year"])
    recipe["joins"]["J"]["from"] = ["S", "E", "metadata_schema"]
    recipe["joins"]["J"]["tier1"]["steps"].append({"action": "polars_join", "right_ingredient": "metadata_schema", "how": "left", "on": "sample_id"})
    sim = Sim(recipe)
    meta = pl.DataFrame({"sample_id": IDS}).lazy()
    (got,) = sim.check([_step()], figure=lambda p: meta, place=lambda n: meta)
    assert set(_held(got)) == {"Pm"} and got.places == () and got.no_place == ("Pm",)


def test_only_row_steps_and_one_condition_once():
    drop = {"id": "d2", "place": "T1:J", "node_type": "drop_column", "params": {"column": "gene"}}
    assert len(Sim().check([drop, _step(), _step(node_id="b", place="T1:S")])) == 1
    assert Sim().check([drop]) == [] and not _note([])


def test_two_conditions_each_have_their_block_and_clean_ones_share_one_line():
    sim = Sim()
    conditions = sim.check([_step(), _step(node_id="b", value=("S3",))])
    note = _note(conditions)
    assert [b.title for b in note.blocks] == [c.short for c in conditions] and [b.parts[0].head for b in note.blocks] == ["Removed sample still in 2 figures"] * 2
    assert conditions[0].short != conditions[1].short
    clean = [_step(node_id=f"{v}{p}", value=(v,), place=p) for v in ("S2", "S3") for p in ("T1:J", "T1:S", "T1:E")]
    got = sim.check(clean)
    ((line,),) = _lines(_note(got))
    assert line == f"For 2 conditions ({got[0].short}; {got[1].short}), no checked figure holds the rows they remove."
    assert "with no sample_id" not in line


def test_conditions_over_the_bound_are_said_and_have_no_end_line():
    nodes = [_step(node_id=f"d{i}", value=(f"X{i}",)) for i in range(MAX_CONDITIONS_CHECKED + 2)]
    got = Sim().check(nodes)
    assert [c.skipped for c in got] == [False] * MAX_CONDITIONS_CHECKED + [True, True]
    note = _note(got)
    assert f"Only the first {MAX_CONDITIONS_CHECKED} conditions are checked; 2 more are not, so rows may remain." in _text(note)
    assert _lines(note)[0][0].startswith(f"For {MAX_CONDITIONS_CHECKED} conditions (")
    assert len(dict(note.listed)["Conditions that are not checked"]) == 2


def test_figures_over_the_bound_are_not_checked_and_no_end_line_is_written():
    plots = {f"P{i}": "S" for i in range(MAX_FIGURES_CHECKED + 2)}
    sim = Sim(_recipe(plots))
    nodes = [_step(), _step(node_id="b", place="T1:S")]
    (got,) = sim.check(nodes)
    assert [n.why for n in got.not_checked] == [OVER_FIGURES] * 2 and got.clean == MAX_FIGURES_CHECKED
    text = _text(_note([got]))
    assert END not in text and f"Only the first {MAX_FIGURES_CHECKED} figures are checked" in text


def test_the_sentence_names_a_few_and_the_full_list_holds_all():
    sim = Sim(_recipe({f"P{i}": "S" for i in range(NAMED + 4)}))
    note = _note(sim.check([_step(place="T1:E")]))
    assert _lines(note)[0][0] == f"Removed sample still in {NAMED + 4} figures"
    assert len(dict(note.listed)["Figures that still hold rows"]) == NAMED + 4


def test_a_step_that_is_removed_again_gives_the_figures_back():
    sim = Sim()
    after = [_step(), _step(node_id="b", place="T1:S")]
    (fewer,) = sim.check(after)
    (back,) = sim.check(after[:1])          # the bin removed the second step
    assert set(_held(fewer)) == {"Pe"} and set(_held(back)) == {"Ps", "Pe"}


def test_a_step_at_a_tier_three_place_leaves_the_places_before_it_named():
    recipe = _recipe({"Pt": "n", "Ps": "S"})
    recipe["joins"]["J"]["tier2"] = {"m": {"ui_label": "m", "from": "J", "steps": [{"action": "polars_select", "exprs": ["sample_id", "val", "gene"]}]}}
    recipe["joins"]["J"]["tier3"] = {"n": {"ui_label": "n", "from": "m", "steps": [{"action": "polars_select", "exprs": ["sample_id", "val"]}]}}
    sim = Sim(recipe)
    real = sim.table

    def table(place, nodes):
        if place == "T3:n":
            return sim._cut(real("T1:J", nodes).select("sample_id", "val"), "T3:n", nodes)
        return real(place, nodes)

    sim.table = table
    assert sim.graph.plot_from("Pt") == "T3:n"
    (got,) = sim.check([_step(place="T3:n")])
    assert set(_held(got)) == {"Ps"} and got.places == ("T1:S",) and got.clean == 1


def test_only_the_first_places_are_named_and_the_rest_are_counted():
    (got,) = Sim().check([_step()])
    many = replace(got, places=tuple(f"T1:{i}" for i in range(PLACES_NAMED + 3)))
    part = _note([many]).blocks[0].parts[1]
    assert part == Part(START_HEADING, places=("T1:0", "T1:1"), more=3)
    for number in (1, PLACES_NAMED):      # as many as are named, or fewer: no "and N more"
        few = replace(got, places=tuple(f"T1:{i}" for i in range(number)))
        assert _note([few]).blocks[0].parts[1].more == 0
    assert dict(_note([many]).listed)["Where to remove them"] == many.places


def test_a_figure_whose_table_has_a_column_of_the_same_name_says_so_and_is_not_counted():
    recipe = _recipe({"Ps": "S", "Pz": "Z", "Pn": "N"})
    recipe["data_schemas"]["Z"] = _schema(["sample_id", "val"], keys=())
    recipe["data_schemas"]["N"] = _schema(["other"], keys=())
    sim = Sim(recipe)
    tables = {"Ps": sim.s, "Pz": sim.s, "Pn": pl.DataFrame({"other": ["x"]})}
    (got,) = sim.check([_step(column="val", value=("a",), place="T1:S")], figure=lambda p: tables[p].lazy())
    assert got.not_checked == (NotChecked("Pz", NOT_FOLLOWED, "val"),) and got.unknown == ("Pn",)
    assert "Pz" not in _held(got) and "T1:Z" not in got.places
    note = _note([got])
    assert note.blocks[0].parts[-2:] == (Part("Look at 1 figure", ("The app cannot tell if it holds the same rows.",), figures=(Figure("Pz", "Pz"),)),
                                        Part(lines=("1 figure shows totals: the app cannot tell if the removed rows are counted in it.",), figures=(Figure("Pn", "Pn"),)))
    listed = dict(note.listed)
    assert listed["Look at these: the app cannot tell if their val holds the same ids"] == (Figure("Pz", "Pz"),)
    assert listed["Figures with totals: the app cannot tell if the removed rows are counted"] == (Figure("Pn", "Pn"),)


def _not_judged(*figures):
    """One condition with these figures not judged, and one that holds rows."""
    return Condition("d1", "val is a", "val", holds=(FigureRows("Ps", "val", 1, 1),), not_checked=figures, short="val is a", on_id=False)


def test_each_group_of_figures_not_checked_says_its_reason_once_and_names_its_figures():
    look = tuple(NotChecked(f"L{i}", NOT_FOLLOWED, "val") for i in range(5))
    other = (NotChecked("B", NOT_READ), NotChecked("C", OVER_FIGURES), NotChecked("D", OVER_FIGURES), NotChecked("F", NOT_FIT))
    item = replace(_not_judged(*look, *other), counted=("K1", "K2", "K3"), unknown=("U",), totals_clean=("Q1", "Q2"))
    note = note_of([item], None, lambda p: f"name {p}", str, entity=SAMPLE)
    parts = note.blocks[0].parts
    assert parts[0].head == "Removed row still in 1 figure" and parts[0].lines == (RIGHT_SENTENCE,)
    assert parts[1].head == "The removed rows may still be counted in 3 figures" and parts[1].more == 3 - FIGURES_NAMED
    assert parts[2] == Part("Look at 5 figures", ("The app cannot tell if they hold the same rows.",), figures=tuple(Figure(f"L{i}", f"name L{i}") for i in range(FIGURES_NAMED)), more=5 - FIGURES_NAMED)
    assert [(p.lines[0], [f.plot for f in p.figures], p.more) for p in parts[3:6]] == [
        (f"1 figure not checked, {NOT_READ}:", ["B"], 0), (f"2 figures not checked, {OVER_FIGURES}:", ["C", "D"], 0), (f"1 figure not checked, {NOT_FIT}:", ["F"], 0)]
    assert parts[6] == Part(lines=("1 figure shows totals: the app cannot tell if the removed rows are counted in it.",), figures=(Figure("U", "name U"),))
    assert parts[7] == Part(lines=("2 figures with totals do not count the removed rows.",))
    lines = note.blocks[0].text()
    assert "name L0" in lines and f"name L1 and {5 - FIGURES_NAMED} more" in lines
    assert sum("same" in line for line in lines) == 1 and not any("nothing to do" in line for line in lines)
    listed = dict(note.listed)
    assert [f.plot for f in listed["Look at these: the app cannot tell if their val holds the same ids"]] == [f"L{i}" for i in range(5)]
    assert [f.plot for f in listed["Figures with totals that may still count the removed rows"]] == ["K1", "K2", "K3"]
    assert [f.plot for f in listed["Figures with totals that do not count the removed rows"]] == ["Q1", "Q2"]
    assert [f.plot for f in listed[f"Not checked, {OVER_FIGURES}"]] == ["C", "D"]
    assert [str(f) for f in listed["Figures that still hold rows"]] == ["name Ps (1 row of 1 sample)"]


def test_no_figure_left_unchecked_writes_no_group_and_one_figure_is_singular():
    note = _note([_not_judged()])
    assert [p.head for p in note.blocks[0].parts] == ["Removed row still in 1 figure"]
    assert not any(head.startswith(("Look at", "Figures with totals", "Not checked")) for head, _ in note.listed)
    one = _note([_not_judged(NotChecked("Z", NOT_FOLLOWED, "val"))]).blocks[0].parts[-1]
    assert one.head == "Look at 1 figure" and one.more == 0 and one.text()[-1] == "Z"


def test_a_table_that_cannot_be_read_and_one_beyond_the_bound_are_never_said_to_lack_the_column():
    recipe = _recipe({"Ps": "S", "Pz": "Z", "Py": "Z"})
    recipe["data_schemas"]["Z"] = _schema(["sample_id", "val"], keys=())
    sim = Sim(recipe)

    class Broken(RuntimeError):
        pass

    def figure(plot):
        if plot == "Pz":
            raise Broken(plot)
        return sim.s.lazy()

    (got,) = sim.check([_step(column="val", value=("a",), place="T1:S")], figure=figure, faults=(Broken,))
    assert NotChecked("Pz", NOT_READ) in got.not_checked
    (got,) = sim.check([_step(column="val", value=("a",), place="T1:S")], figure=lambda p: sim.s.lazy(), max_figures=1)
    assert [n.why for n in got.not_checked] == [OVER_FIGURES, OVER_FIGURES]


def test_two_figures_with_the_same_name_stay_apart_by_their_names_and_ids():
    from utils.display_names import PLOT, shown_name, shown_names
    recipe = _recipe({"Ps": "S", "Pz": "Z", "Py": "Z"})
    recipe["data_schemas"]["Z"] = _schema(["sample_id", "val"], keys=())
    for plot in ("Pz", "Py"):
        recipe["analysis_groups"]["g"]["plots"][plot]["ui_label"] = "Same name"
    names = shown_names(recipe)
    sim = Sim(recipe)
    got = sim.check([_step(column="val", value=("a",), place="T1:S")], figure=lambda p: sim.s.lazy())
    part = note_of(got, None, lambda p: shown_name(names, PLOT, p), str, entity=SAMPLE).blocks[0].parts[-1]
    assert [f.plot for f in part.figures] == ["Pz", "Py"] and len({f.name for f in part.figures}) == 2


def test_on_a_table_with_no_step_the_words_speak_of_no_step_there():
    held = Sim().check([_step()])
    text = _text(note_of(held, None, str, str, here=False, entity=SAMPLE))
    assert text.startswith("Removed sample still in 2 figures") and "this step" not in text and "removed here" not in text
    clean = Sim().check([_step(), _step(node_id="b", place="T1:S"), _step(node_id="c", place="T1:E")])
    assert _lines(note_of(clean, None, str, str, here=False, entity=SAMPLE)) == [("No checked figure holds rows your step removes.",)]


def test_the_shared_end_line_keeps_the_number_that_cannot_be_checked():
    recipe = _recipe({"Ps": "S", "Pz": "Z"})
    recipe["data_schemas"]["Z"] = _schema(["sample_id"], keys=())
    sim = Sim(recipe)
    nodes = [_step(node_id=v, value=(v,), place="T1:S") for v in ("S2", "S3")]
    got = sim.check(nodes, figure=lambda p: sim.figure("Ps", nodes).lazy())
    (box,) = _note(got).blocks
    assert box.parts[1:] == (Part("Look at 1 figure", ("The app cannot tell if it holds the same samples.",), figures=(Figure("Pz", "Pz"),)),)
    differ = [got[0], replace(got[1], not_checked=got[1].not_checked * 2)]
    heads = [p.head for p in _note(differ).blocks[0].parts[1:]]
    assert heads == [got[0].short, "Look at 1 figure", got[1].short, "Look at 2 figures"]


# ---------------------------------------------------------------------------------------------------------------- the property on the demo

UNLINKED = {"phenotype_genome_length_fragmentation", "qa_sequence_type_missing", "qa_year_label", "qa_facet_by_mapping", "qa_aggregated_no_key"}   # their tables declare no link to the sample id the app can follow


@pytest.fixture(scope="module")
def demo(tmp_path_factory):
    world = World(tmp_path_factory.mktemp("removal"))
    originals, places = {}, {}
    yield world, originals, places
    clear_data_analysis_recipe_cache()


@pytest.mark.parametrize("order", [0, 1, 2])
@pytest.mark.parametrize("start", ["T1:ResFinder", "T1:VirulenceFinder", "T1:Quast"])
def test_on_the_demo_the_note_says_a_figure_holds_rows_exactly_when_it_does(demo, start, order):
    world, originals, places = demo
    graph, plans, audit = world.graph, world.plans, world.audit()
    victim, rnd = demo_sample(), random.Random(order)
    nodes = [world.node(start, value=victim)]

    def original(cache, key, build):
        if key not in cache:
            cache[key] = build().collect().lazy()
        return cache[key]

    def figure(plot):
        found = audit.plot_lazy(RECIPE_ID, plot, nodes, plans)
        return found if found is not None else original(originals, plot, lambda: world.original_table(plot).lazy())

    def place(node):
        found = audit.place_lazy(RECIPE_ID, node, nodes, plans)
        return found if found is not None else original(places, node, lambda: world.original_place(node))

    for _step_number in range(30):
        where = {}
        for n in nodes:
            where.setdefault(str(n["id"]), []).append(effective_place(graph, n))
        (got,) = check_conditions(graph, plans, nodes, lambda i, at=where: at.get(i, []), figure, place, ["sample_id"])
        really, without = {}, set()
        for plot in graph.plots():
            table = figure(plot).collect()
            if "sample_id" not in table.columns:
                without.add(plot)
            elif plot not in UNLINKED:
                rows = table.filter(pl.col("sample_id").cast(pl.String) == victim).height
                if rows:
                    really[plot] = rows
        assert {f.plot: f.rows for f in got.holds} == really, (start, order, [n["place"] for n in nodes])
        cannot = {n.plot for n in got.not_checked}
        totals = [*got.counted, *got.totals_clean, *got.unknown]
        # the four figures whose table has a column of that name, not linked: said as a fact
        assert {n.plot for n in got.not_checked if n.same_name} == UNLINKED - {"qa_aggregated_no_key"}
        assert cannot | set(totals) == without | UNLINKED and not cannot & set(totals) and len(totals) == len(set(totals))
        assert got.clean == len(graph.plots()) - len(cannot) - len(totals) - len(really)
        text = _text(note_of([got], None, str, str, entity=SAMPLE))
        assert (END in text) == (not really and not got.counted)
        if not really and not got.counted:
            break
        assert got.places, "a figure holds rows and no place is offered"
        assert all(graph.chosen_places_problem([p]) is None for p in got.places)
        pick = got.places[0] if order == 0 else rnd.choice(list(got.places))
        nodes.append(world.node(pick, value=victim))
    else:
        raise AssertionError("following the advice does not end")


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
    # (a) something left in a figure, no look-alike
    assert Sim().check([_step()])[0].holds and lookalikes_remaining(_ids("S1", "S2", "S3"), _ids("S1", "S3"), ["sample_id"]) is None
    # nothing left, a look-alike remains
    assert Sim(s=pl.DataFrame({"sample_id": ["S1"], "val": ["a"]}), e=pl.DataFrame({"sample_id": ["S1"], "gene": ["g"]})).check([_step()])[0].holds == ()
    assert lookalikes_remaining(_ids("S2", "s2"), _ids("s2"), ["sample_id"]) is not None


def test_the_head_says_what_is_still_there():
    """A condition on a column that is not a sample id removes rows, not samples; one or several follows what is still there, not the number of figures."""
    (by_value,) = Sim().check([_step(column="gene", value=("g",), place="T1:J")])
    assert not by_value.on_id
    assert _note([by_value]).blocks[0].parts[0].head == "Removed rows still in 1 figure"
    (one,) = Sim(_recipe({"Ps": "S"})).check([_step(place="T1:E")])
    assert _note([one]).blocks[0].parts[0].head == "Removed sample still in 1 figure"


# ------------------------------------------------------------- a value worked out before the removal: "does not count them" only when it is proved (question 609)

_FLAG = {"action": "polars_with_columns", "named_exprs": {"genes_of_sample": "pl.col('gene').count().over('sample_id')"}}
_ONE = {"action": "polars_unique", "subset": ["sample_id"], "keep": "first", "maintain_order": True}
_COUNT = {"action": "polars_group_by", "by": ["genes_of_sample"], "maintain_order": True, "named_aggs": {"n": "pl.len()"}}
_PLAIN = {"action": "polars_with_columns", "named_exprs": {"genes_of_sample": "pl.col('gene').str.slice(0, 3)", "kind": "pl.col('gene').str.slice(0, 1)"}}


def _flagged(*, e_steps=(), j_steps=()):
    """E (one row per sample and gene) joined onto S as J; `one` keeps one row per sample; `counts` counts the samples and has no gene column: the plot Pn reads it."""
    recipe = _recipe({"Pn": "counts"}, j_steps=list(j_steps))
    recipe["data_schemas"]["E"]["tier1"]["steps"] = list(e_steps)
    recipe["joins"]["J"]["from"] = ["E", "S"]      # the rows come from E, the table that has the column
    recipe["joins"]["J"]["tier1"]["steps"][0]["right_ingredient"] = "S"
    recipe["joins"]["J"]["tier2"] = {"one": {"ui_label": "one", "from": "J", "steps": [_ONE]}}
    recipe["joins"]["J"]["tier3"] = {"counts": {"ui_label": "counts", "from": "one", "steps": [_COUNT]}}
    return recipe


def _told(recipe, step):
    """What is said of the figure Pn. The tables hold what matters here: the column of the condition is there up to `one` and holds no removed row any more, the figure's table has not got it."""
    sim = Sim(recipe)
    left = pl.DataFrame({"sample_id": ["S1", "S3"], "gene": ["g", "g"], "kind": ["g", "g"]}).lazy()
    figure = pl.DataFrame({"genes_of_sample": [1], "n": [2]}).lazy()
    (got,) = sim.check([step], figure=lambda p: figure, place=lambda n: figure if n.startswith("T3") else left)
    return got


def _no_gene(place="T1:J", column="gene"):
    return _step(column=column, value=("sul1",), place=place)


def test_a_flag_of_the_sample_worked_out_before_the_removal_is_not_said_to_leave_the_removed_rows_out():
    got = _told(_flagged(j_steps=[_FLAG]), _no_gene())
    assert got.totals_clean == () and got.unknown == ("Pn",) and got.counted == ()
    text = _text(_note([got]))
    assert "does not count" not in text and "the app cannot tell if the removed rows are counted in it" in text


def test_the_same_flag_worked_out_after_a_removal_at_the_source_does_not_count_the_removed_rows():
    got = _told(_flagged(j_steps=[_FLAG]), _no_gene("T1:E"))
    assert got.totals_clean == ("Pn",) and got.unknown == ()


def test_a_figure_with_no_value_worked_out_before_the_removal_is_said_not_to_count_the_removed_rows():
    got = _told(_flagged(j_steps=[_PLAIN]), _no_gene())
    assert got.totals_clean == ("Pn",) and got.unknown == ()


@pytest.mark.parametrize("before", [
    {"action": "polars_with_columns", "named_exprs": {"z": "(pl.col('val') - pl.col('val').mean()) / pl.col('val').std()"}},
    {"action": "polars_with_columns", "named_exprs": {"r": "pl.col('val').rank()"}},
    {"action": "polars_rank", "column": "val"},
    {"action": "polars_with_columns", "named_exprs": {"previous": "pl.col('val').shift(1)"}},
    {"action": "polars_remove", "predicates": "pl.len().over('sample_id') > 1"},
    {"action": "polars_unique", "subset": ["sample_id"]},
    {"action": "polars_group_by", "by": ["sample_id", "gene"], "named_aggs": {"n": "pl.len()"}},
    {"action": "an_action_nobody_knows"},
])
def test_a_value_or_a_choice_of_rows_made_before_the_removal_is_not_proved_clean(before):
    got = _told(_flagged(e_steps=[before]), _no_gene("T1:E"))
    assert got.totals_clean == () and got.unknown == ("Pn",)


def test_a_condition_on_a_column_made_late_is_judged_by_what_was_worked_out_before_it():
    late = _no_gene("T2:one", "kind")
    assert _told(_flagged(j_steps=[_PLAIN]), late).totals_clean == ()          # `one` keeps one row per sample: which one it kept was chosen with the removed rows there
    recipe = _flagged(j_steps=[_PLAIN])
    recipe["joins"]["J"]["tier2"]["one"]["steps"] = [_PLAIN]
    assert _told(recipe, late).totals_clean == ("Pn",)
    recipe["joins"]["J"]["tier1"]["steps"].append(_FLAG)
    assert _told(recipe, late).unknown == ("Pn",)


def test_every_row_by_row_action_is_registered():
    from app.shared.catalogues import action_schemas

    assert audit_readers._ROW_ACTIONS <= set(action_schemas())


@pytest.mark.parametrize("step, answer", [
    ({"action": "polars_with_columns",
      "named_exprs": {"a": "pl.col('b').str.to_lowercase()"}}, True),
    ({"action": "polars_with_columns",
      "named_exprs": {"a": "pl.col('b').sum()"}}, False),
    ({"action": "polars_with_columns",
      "named_exprs": {"a": "pl.col('b').str.join(',')"}}, False),
    ({"action": "polars_with_columns",
      "named_exprs": {"a": "pl.col('b').fill_null(strategy='forward')"}}, False),
    ({"action": "polars_with_columns",
      "named_exprs": {"a": "pl.col("}}, False),
    ({"action": "polars_join", "right_ingredient": "S", "how": "left"}, True),
    ({"action": "polars_join", "right_ingredient": "S", "how": "full"}, False),
])
def test_what_is_read_as_row_by_row(step, answer):
    assert audit_readers.row_by_row(step) is answer


def _formula(text):
    return {"action": "polars_with_columns", "named_exprs": {"a": text}}


@pytest.mark.parametrize("text", [
    "pl.col('gene').is_in(pl.col('flagged'))",
    "pl.col('gene').is_in('flagged')",                      # a single string names a column here
    "pl.col('gene').replace(pl.col('old'), pl.col('new'))",
    "pl.col('gene').replace_strict(pl.col('old'), 'x')",
    "pl.col('gene').str.replace_many(pl.col('old'), 'x')",
    "pl.col('gene').str.contains_any(pl.col('flagged'))",
    "pl.col('gene').str.contains_any('flagged')",
    "pl.col('gene').str.extract_many(pl.col('flagged').implode())",
    "pl.col('gene').cat.get_categories()",
    "pl.col('day').str.to_date()",                          # the format is guessed from the whole column
    "pl.col('a').a_method_nobody_knows(pl.col('b'))",
    "pl.col('a').str.contains(pl.col('b'))",                # not known to pair the columns row with row
])
def test_a_formula_that_reads_a_whole_column_or_is_not_known_is_not_row_by_row(text):
    assert audit_readers.row_by_row(_formula(text)) is False


@pytest.mark.parametrize("text", [
    "pl.col('gene').is_in(['tet', 'sul1'])",
    "pl.col('gene').replace({'tet': 'x'})",
    "pl.col('gene').str.replace_many(['a'], ['b'])",
    "pl.col('gene').str.contains('sul')",
    "pl.col('day').str.to_date('%Y-%m-%d')",
    "pl.col('gene').cast(pl.String).fill_null(pl.col('other'))",
    "pl.col('a').eq(pl.col('b'))",
    "pl.when(pl.col('a') > pl.col('b')).then(pl.col('a')).otherwise(pl.lit(0))",
])
def test_a_formula_that_pairs_columns_row_with_row_or_takes_written_values_is_row_by_row(text):
    assert audit_readers.row_by_row(_formula(text)) is True


def test_a_flag_against_a_whole_column_is_not_said_to_leave_the_removed_rows_out():
    flag = {"action": "polars_with_columns", "named_exprs": {"genes_of_sample": "pl.col('gene').is_in(pl.col('sample_id'))"}}
    got = _told(_flagged(j_steps=[flag]), _no_gene())
    assert got.totals_clean == () and got.unknown == ("Pn",)


def _side_branch(*side_steps):
    """A branch of E that is not built on J (where the step is written): a value made there, then the recipe's own filter; the plot Pn reads it."""
    recipe = _flagged(j_steps=[_PLAIN])
    recipe["data_schemas"]["E"]["tier2"] = {"side": {"ui_label": "side", "from": "E", "steps": [
        *side_steps, {"action": "modif_filter", "column": "gene", "op": "ne", "value": "sul1", "na": "keep"}]}}
    recipe["data_schemas"]["E"]["tier3"] = {"side_counts": {"ui_label": "side counts", "from": "side", "steps": [_COUNT]}}
    recipe["analysis_groups"]["g"]["plots"]["Pn"]["from"] = "side_counts"
    return recipe


def test_a_value_made_before_the_recipes_own_filter_on_another_branch_is_not_said_to_leave_the_removed_rows_out():
    count = {"action": "polars_with_columns", "named_exprs": {"genes_of_sample": "pl.len().over('sample_id')"}}
    got = _told(_side_branch(count), _no_gene())
    assert got.totals_clean == () and got.unknown == ("Pn",)


def test_another_branch_with_no_value_made_over_rows_does_not_count_the_removed_rows():
    got = _told(_side_branch(), _no_gene())
    assert got.totals_clean == ("Pn",) and got.unknown == ()


def test_a_value_made_before_the_recipes_own_filter_on_a_side_that_is_joined_later_is_not_said_to_leave_the_removed_rows_out():
    """The place nearest to the figure is built on the place of the step, but joins a side that is not: the side counted the rows before the recipe dropped them."""
    count = {"action": "polars_with_columns", "named_exprs": {"of_sample": "pl.len().over('sample_id')"}}
    keep = {"action": "modif_filter", "column": "gene", "op": "ne", "value": "sul1", "na": "keep"}
    recipe = _flagged(j_steps=[_PLAIN])
    recipe["data_schemas"]["F"] = _schema(["sample_id", "gene"])
    recipe["data_schemas"]["F"]["tier1"]["steps"] = [count, keep]
    recipe["joins"]["K"] = {"from": ["J", "F"], "tier1": {"steps": [{"action": "polars_join", "right_ingredient": "F", "how": "left", "on": ["sample_id", "gene"]}]}}
    recipe["joins"]["K"]["tier2"] = {"k_one": {"ui_label": "k one", "from": "K", "steps": [_PLAIN]}}
    recipe["joins"]["K"]["tier3"] = {"k_counts": {"ui_label": "k counts", "from": "k_one", "steps": [_COUNT]}}
    recipe["analysis_groups"]["g"]["plots"]["Pn"]["from"] = "k_counts"
    got = _told(recipe, _no_gene())
    assert got.totals_clean == () and got.unknown == ("Pn",)


def test_one_sample_or_several_follows_the_samples_and_not_the_figures():
    def head(*holds):
        item = Condition("d1", "w", "sample_id", holds=holds, short="w", on_id=True)
        return note_of([item], None, str, str, entity=SAMPLE).warnings[0]

    one_figure_two_samples = head(FigureRows("Ps", "sample_id", 2, 2, 0, ("S1", "S2")))
    two_figures_one_sample = head(FigureRows("Ps", "sample_id", 1, 1, 0, ("S1",)), FigureRows("Pe", "sample_id", 3, 1, 0, ("S1",)))
    two_figures_two_samples = head(FigureRows("Ps", "sample_id", 1, 1, 0, ("S1",)), FigureRows("Pe", "sample_id", 1, 1, 0, ("S2",)))
    assert one_figure_two_samples == "Removed samples still in 1 figure"
    assert two_figures_one_sample == "Removed sample still in 2 figures"
    assert two_figures_two_samples == "Removed samples still in 2 figures"


@pytest.mark.parametrize("value, one", [(("S2",), True), (("S2", "S3"), False)])
def test_only_a_condition_that_names_one_sample_to_remove_speaks_of_one_sample(value, one):
    (got,) = Counts().check([_step(place="T2:a", value=value)])
    assert got.counted == ("Pb",) and got.one is one
    note = _note([got])
    said = "The removed sample may" if one else "What was removed may"
    assert said in _text(note) and note.warnings == (f"{said.removesuffix(' may')} may still be counted in 1 figure",)
    assert ("The removed samples" in _text(note)) is False      # no number of samples is said where none is known


@pytest.mark.parametrize("params, one", [({"op": "ne", "value": "S2"}, True), ({"op": "ne", "value": ["S2"]}, True), ({"op": "not_in", "value": ["S2"]}, True),
                                         ({"op": "not_in", "value": ["S2", "S3"]}, False), ({"op": "eq", "value": "S2"}, False), ({"op": "lt", "value": 2}, False)])
def test_how_many_are_removed_is_known_only_for_a_condition_that_names_one_value_to_remove(params, one):
    assert _removes_one_value(params) is one


def test_a_value_that_matches_nothing_is_not_spoken_of_as_a_removed_sample():
    (got,) = Counts().check([_step(place="T2:a", op="not_in", value=("S9",))])
    assert got.holds == () and got.counted == () and got.totals_clean and got.one is False
    assert "the removed sample." not in _text(_note([got])) and "do not count what was removed." in _text(_note([got]))
