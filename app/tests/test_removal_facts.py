"""What a removal takes away from a figure (items 615, 628, 632, 651, 652): each sentence, and the cases where it must NOT be said.

# @deps
# consumes: app/modules/removal_facts.py
# @end_deps
"""
from types import SimpleNamespace

import polars as pl

from app.modules import removal_facts as R
from utils.entity_words import EntityWords

SAMPLE = EntityWords("sample", "samples")
HITS = pl.DataFrame({"sample_id": ["a", "a", "b", "c", "d"], "plasmid": ["X", "Y", "Y", None, "X"], "identity": [99.0, 99.0, 99.0, None, 50.0]}).lazy()


class Graph:
    """A figure `p` that reads `counts`, which groups the lines of the table `hits`."""

    def __init__(self, counts_steps=({"action": "polars_group_by"},), from_="T2:counts"):
        self.from_ = from_
        self.steps = {"T1:hits": [], "T2:counts": list(counts_steps), "P:p": []}
        self.above = {"P:p": [from_], "T2:counts": ["T1:hits"], "T1:hits": []}

    def places(self):
        return ["T1:hits", "T2:counts"]

    def parents(self, node):
        return self.above[node]

    def node(self, node):
        return SimpleNamespace(steps=self.steps[node])


def keep(condition):
    return HITS.filter(condition)


def facts(after, graph=None, written=("T1:hits",), ids=("sample_id",), run=None, counts_after=None):
    tables = {"T1:hits": (HITS, after), "T2:counts": (pl.LazyFrame({"plasmid": ["X"], "n": [2]}), counts_after if counts_after is not None else pl.LazyFrame({"plasmid": ["X"], "n": [1]}))}
    return R.figure_facts(graph or Graph(), "p", tables.__getitem__, run or (lambda node, lf, steps: lf), list(ids), written)


def lines(f, no_value=(), entity=SAMPLE):
    return [line.text for line in R.trial_lines([f] if f is not None else [], list(no_value), entity, lambda node: "Plasmid counts")]


def test_a_count_figure_is_judged_on_the_table_above_it():
    found = facts(keep(pl.col("plasmid") == "X"))
    assert (found.before, found.after, found.gone, found.fewer, found.why) == (4, 2, ("b", "c"), ("a",), "")
    assert lines(found) == ["2 of 4 samples would no longer be counted in: Plasmid counts.",
                            "1 sample stays, with some lines removed. In the figure, those lines look as if they had never been there."]


def test_a_removal_that_takes_no_id_away_says_only_the_lines():
    found = facts(HITS.filter((pl.col("sample_id") != "a") | (pl.col("plasmid") == "X")))
    assert found.gone == () and found.fewer == ("a",)
    assert not any("no longer" in line for line in lines(found))


def test_an_id_that_is_gone_is_not_also_told_as_staying():
    found = facts(keep(pl.col("sample_id") != "a"))
    assert found.gone == ("a",) and found.fewer == ()
    assert not any("stay" in line for line in lines(found))


def test_a_removal_of_no_line_says_nothing():
    assert lines(facts(HITS)) == []


def test_a_sample_the_recipe_itself_leaves_out_before_counting_is_not_told_as_lost():
    """The counts place drops hits of low identity before it groups: "d" is never counted, so removing it takes nothing away."""
    graph = Graph(counts_steps=({"action": "polars_filter_stub"}, {"action": "polars_group_by"}))
    found = facts(keep(pl.col("sample_id") != "d"), graph=graph, run=lambda node, lf, steps: lf.filter(pl.col("identity") > 90))
    assert found.gone == () and found.before == 2


def test_only_the_steps_before_the_grouping_are_run():
    seen = []
    graph = Graph(counts_steps=({"action": "one"}, {"action": "polars_group_by"}, {"action": "polars_sort"}))
    facts(keep(pl.col("sample_id") != "a"), graph=graph, run=lambda node, lf, steps: seen.append((node, [s["action"] for s in steps])) or lf)
    assert seen and all(s == ("T2:counts", ["one"]) for s in seen)


def test_a_step_after_the_grouping_that_can_take_rows_out_says_it_cannot_tell_and_a_left_join_does_not():
    removal = keep(pl.col("sample_id") != "a")
    for step in ({"action": "modif_filter"}, {"action": "polars_join", "how": "inner"}, {"action": "polars_unique"}):
        assert facts(removal, graph=Graph(counts_steps=({"action": "polars_group_by"}, step))).why == R.ROWS_AFTER, step
    for step in ({"action": "polars_join", "how": "left"}, {"action": "polars_fill_null"}, {"action": "step_complete"}):
        assert facts(removal, graph=Graph(counts_steps=({"action": "polars_group_by"}, step))).why == "", step


def test_a_recipe_step_that_cannot_be_run_says_it_cannot_tell():
    def fail(node, lf, steps):
        raise ValueError("needs a table that is not here")
    found = facts(keep(pl.col("sample_id") != "a"), graph=Graph(counts_steps=({"action": "polars_join"},)), run=fail)
    assert found.why == R.NOT_RUN
    assert lines(found) == ["The app cannot tell how many samples Plasmid counts would still count."]


def test_without_a_sample_id_no_number_is_made_up():
    found = facts(keep(pl.col("sample_id") != "a"), ids=("isolate",))
    assert found.why == R.NO_ID and not any(char.isdigit() for char in lines(found)[0])


def test_a_step_between_the_counting_table_and_the_figure_is_not_judged():
    assert facts(HITS, written=("T2:counts",)).why == R.STEP_BETWEEN


def test_a_figure_that_holds_the_id_is_judged_on_its_own_table():
    found = R.figure_facts(Graph(from_="T1:hits"), "p", lambda node: (HITS, keep(pl.col("sample_id") != "a")), lambda *a: pl.LazyFrame(), ["sample_id"], ())
    assert found.gone == ("a",)


def cond(column, op, value, na="remove"):
    return {"column": column, "op": op, "value": value, "na": na}


def test_the_hint_is_said_only_for_lines_that_ticking_the_box_of_that_condition_would_keep():
    assert R.no_value_count(HITS, [cond("plasmid", "eq", "X")]) == {"plasmid": 1}
    assert R.no_value_count(HITS, [cond("plasmid", "eq", "X", na="keep")]) == {}                     # ticked: nothing to say
    assert R.no_value_count(HITS, [cond("plasmid", "eq", "X", na="keep"), cond("identity", "ge", 90.0)]) == {"identity": 1}    # the empty line goes by identity, not by plasmid
    assert R.no_value_count(HITS, [cond("plasmid", "eq", "X"), cond("identity", "ge", 90.0)]) == {"plasmid": 0, "identity": 0}, "each alone keeps nothing: ticking one box would not bring the line back"
    assert R.no_value_count(HITS, [cond("absent", "eq", "X")]) == {}
    assert R.no_value_count(HITS, [cond("plasmid", "has_value", None)]) == {}, "`has a value` has no box: no advice to tick one"
    said = lines(None, no_value=[("plasmid", 1)])
    assert said == ['1 removed line has no value in plasmid. To keep it, tick "Keep the rows with no value in this column" and try again.']
    assert lines(None, no_value=[("plasmid", 0)]) == []


def test_the_word_is_the_recipes_own():
    found = facts(keep(pl.col("plasmid") == "X"))
    said = lines(found, entity=EntityWords("farm", "farms"))
    assert said[0].startswith("2 of 4 farms") and said[1].startswith("1 farm stays")
    assert lines(found, entity=EntityWords())[0].startswith("2 of 4 entities")


def test_the_same_facts_of_two_figures_are_one_sentence():
    a = R.FigureFacts("p", "sample_id", 4, 2, ("b", "c"), ("a",))
    b = R.FigureFacts("q", "sample_id", 4, 2, ("b", "c"), ("a",))
    said = [line.text for line in R.trial_lines([a, b], [], SAMPLE, lambda node: node[2:].upper())]
    assert said[0] == "2 of 4 samples would no longer be counted in: P, Q." and len(said) == 2


def test_a_hit_the_recipe_replaces_by_a_placeholder_line_is_still_a_lost_line():
    """The counts place keeps a sample's placeholder only when no hit of it is left: a removal then swaps one line for another and the number of lines does not change."""
    table = pl.LazyFrame({"sample_id": ["a", "a", "b", "b"], "plasmid": ["X", None, "Y", None]})
    after = table.filter(pl.col("plasmid").is_null() | (pl.col("plasmid") == "X"))
    step = lambda node, lf, steps: lf.filter(~(pl.col("plasmid").is_null() & pl.col("plasmid").is_not_null().any().over("sample_id"))).with_columns(n=pl.len().over("plasmid"))
    graph = Graph(counts_steps=({"action": "polars_remove"}, {"action": "polars_group_by"}))
    found = R.figure_facts(graph, "p", {"T1:hits": (table, after), "T2:counts": (pl.LazyFrame({"n": [2]}), pl.LazyFrame({"n": [1]}))}.__getitem__, step, ["sample_id"], ("T1:hits",))
    assert (found.gone, found.fewer) == ((), ("b",)), "a keeps its hit; b loses its only hit and stays as a placeholder"


def test_after_the_steps_were_added_the_same_lines_say_what_is_no_longer_counted():
    found = facts(keep(pl.col("plasmid") == "X"))
    said = [line.text for line in R.trial_lines([found], [], SAMPLE, lambda node: "Plasmid counts", done=True)]
    assert said[0] == "2 of 4 samples are no longer counted in: Plasmid counts." and not any("would" in s for s in said)
    one = facts(keep(pl.col("sample_id") != "a"))
    assert [line.text for line in R.trial_lines([one], [], SAMPLE, lambda node: "F", done=True)] == ["1 of 4 samples is no longer counted in: F."]
    unknown = facts(keep(pl.col("sample_id") != "a"), ids=("isolate",))
    assert [line.text for line in R.trial_lines([unknown], [], SAMPLE, lambda node: "F", done=True)] == ["The app cannot tell how many samples F still counts."]


def test_the_warning_of_the_closed_box_counts_the_lost_ids_and_the_figures():
    a = R.FigureFacts("p", "sample_id", 4, 2, ("b", "c"), ("a",))
    b = R.FigureFacts("q", "sample_id", 4, 3, ("b",))
    assert R.heading_warning([a], SAMPLE) == "2 samples no longer counted in 1 figure"
    assert R.heading_warning([a, R.FigureFacts("r", "sample_id", 4, 2, ("b", "c"))], SAMPLE) == "2 samples no longer counted in 2 figures"
    assert R.heading_warning([a, b], SAMPLE) == "samples no longer counted in 2 figures", "different ids: no one number is true"
    assert R.heading_warning([R.FigureFacts("p", "sample_id", 4, 4, (), ("a",)), R.FigureFacts("q", why=R.NO_ID)], SAMPLE) == "cannot tell for 1 figure", "lines lost and cannot tell: no id is said to be gone, and the silence is not 'nothing changed'"
    assert R.heading_warning([R.FigureFacts("p", "sample_id", 4, 4)], SAMPLE) is None
    unknown = [R.FigureFacts("q", why=R.NO_ID), R.FigureFacts("s", why=R.ROWS_AFTER)]
    assert R.heading_warning(unknown, SAMPLE) == "cannot tell for 2 figures"
    assert R.heading_warning([a, *unknown], SAMPLE) == "2 samples no longer counted in 1 figure; cannot tell for 2 figures"
