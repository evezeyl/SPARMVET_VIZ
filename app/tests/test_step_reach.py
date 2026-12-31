"""The choice "every plot that reads this table" or "only one plot" and the sentence that says which place holds the step (D-1456, D-1469, D-1475, D-1514, D-1612). Pure rule, no Shiny.

The recipe is `from_s5_recipes.raw()`: on T the named T2 t2a and t2b, the named T3 t3a (read by TWO plots, p_3 and p_3b) and t3b; the join J of T and U. Words are PROVISIONAL: the tests check what is
named, not the sentences.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_step_reach.py -q
"""
import pytest

from app.modules import step_reach as sr
from app.tests.from_s5_recipes import raw
from utils.display_names import plot_name_with_id, plot_namer
from utils.recipe_graph import build_graph
from utils.step_for_one_plot import with_place_for_one_plot


def label(plot):
    return f"<{plot}>"


def name(node):
    return f"[{node}]"


@pytest.fixture()
def recipe():
    return raw()


@pytest.fixture()
def graph(recipe):
    return build_graph(recipe)


def brute_force_readers(graph, place):
    """The plots whose way back to the sources goes through `place` (or that read it): found by walking back from every plot, not by the function under test."""
    return [p for p in graph.plots() if place == graph.plot_from(p) or place in graph.lineage_back(graph.plot_from(p))]


@pytest.mark.parametrize("place", ["T1:T", "T1:U", "T1:J", "T2:t2a", "T2:t2b", "T3:t3a", "T3:t3b"])
def test_the_plots_listed_before_the_step_are_the_plots_built_from_the_place(graph, place):
    """T1, a named T2 and a named T3: the list the screen shows is the list of plots that really change (the step reaches every descendant, D-1475)."""
    assert sr.readers_of(graph, place) == brute_force_readers(graph, place)


def test_a_figure_a_source_and_a_stale_id_have_no_readers(graph):
    assert sr.readers_of(graph, "P:p_t") == [] and sr.readers_of(graph, None) == [] and sr.readers_of(graph, "T3:gone") == []


def test_the_choice_is_offered_for_one_place_with_two_or_more_plots_only(graph):
    assert sr.offered(graph, ["T3:t3a"]) and sr.offered(graph, ["T1:T"]) and sr.offered(graph, ["T2:t2a"])
    assert not sr.offered(graph, ["T3:t3b"]), "one plot reads it: nothing to choose"
    assert not sr.offered(graph, ["T1:T", "T2:t2a"]), "a step for one plot is written for one place"
    assert not sr.offered(graph, [])


def test_the_options_put_every_reader_first_and_the_plot_open_next(graph):
    options = sr.choices(graph, "T3:t3a", label, open_plot="p_3b")
    assert list(options) == [sr.ALL, "plot:p_3b", "plot:p_3"]
    assert "2" in options[sr.ALL] and "<p_3b>" in options["plot:p_3b"]
    assert list(sr.choices(graph, "T3:t3a", label, open_plot="p_b")) == [sr.ALL, "plot:p_3", "plot:p_3b"], "a plot that does not read the place is not offered"


@pytest.mark.parametrize("value, plot", [(sr.ALL, None), ("plot:p_3", "p_3"), ("", None), (None, None), ("plot:", None), ("p_3", None)])
def test_the_plot_of_a_value(value, plot):
    assert sr.plot_of_choice(value) == plot


def test_every_reader_is_the_default_and_its_sentence_lists_the_plots_by_name(recipe, graph):
    plan = sr.plan_for(recipe, graph, "T3:t3a", sr.ALL, label, name)
    assert plan.plot is None and plan.node == "T3:t3a" and not plan.problem and not plan.made
    assert "<p_3>" in plan.sentence and "<p_3b>" in plan.sentence and "<p_b>" not in plan.sentence and "[T3:t3a]" in plan.sentence
    top = sr.plan_for(recipe, graph, "T1:T", None, label, name)
    assert all(f"<{p}>" in top.sentence for p in ("p_t", "p_a", "p_3", "p_3b", "p_b", "p_j"))


def test_a_place_with_one_reader_says_so_and_a_place_with_none_says_no_figure_changes(recipe, graph):
    assert "<p_b>" in sr.plan_for(recipe, graph, "T3:t3b", sr.ALL, label, name).sentence
    recipe["data_schemas"]["U"]["tier2"] = {"u2": {"ui_label": "U2", "from": "U", "steps": []}}
    assert "no figure changes" in sr.plan_for(recipe, build_graph(recipe), "T2:u2", sr.ALL, label, name).sentence


@pytest.mark.parametrize("plot, place, node, made, words", [
    ("p_b", "T1:T", "T3:t3b", False, "which only this plot reads"),                  # the only reader of its named T3: the place itself, nothing made
    ("p_a", "T1:T", "T3:audit_for_p_a", True, "named T3"),                             # reads a named T2 that others read: the empty tier before the plot
    ("p_t", "T1:T", "T2:audit_for_p_t", True, "named T2"),                             # reads a T1 that others read: a new named T2
    ("p_3", "T3:t3a", "PS:audit_for_p_3", True, "steps for this plot"),                # reads a shared named T3: the node, the last resort
])
def test_one_plot_is_written_at_the_regular_place_first_and_the_sentence_says_which(recipe, graph, plot, place, node, made, words):
    plan = sr.plan_for(recipe, graph, place, sr.ONE_PREFIX + plot, label, name)
    assert plan.plot == plot and plan.node == node and plan.made is made and not plan.problem
    assert words in plan.sentence and f"<{plot}>" in plan.sentence


def test_the_sentence_names_the_plots_that_keep_their_table(recipe, graph):
    plan = sr.plan_for(recipe, graph, "T3:t3a", "plot:p_3", label, name)
    assert "<p_3b> keep their table" in plan.sentence
    assert "<p_3> keep" not in plan.sentence


def test_a_plot_that_has_its_own_place_gets_the_next_step_there_and_no_second_node(recipe, graph):
    made, _plan = with_place_for_one_plot(recipe, "p_3")
    again = sr.plan_for(made, graph, "T3:t3a", "plot:p_3", label, name)
    assert again.node == "PS:audit_for_p_3" and not again.made and "which only this plot reads" in again.sentence


def test_the_default_is_unchanged_by_the_choice_being_offered(recipe, graph):
    """The user is never moved to a plot by the app: with no choice, or the word `all`, the step is written at the place shown, and no place is made."""
    for value in (sr.ALL, None, "", "garbage"):
        plan = sr.plan_for(recipe, graph, "T3:t3a", value, label, name)
        assert plan.plot is None and plan.node == "T3:t3a" and not plan.made


def test_a_stale_choice_stops_the_step_with_one_sentence_and_is_never_turned_into_another(recipe, graph):
    assert sr.choice_problem(graph, ["T3:t3a"], "plot:p_b") == sr.STALE_CHOICE
    plan = sr.plan_for(recipe, graph, "T3:t3a", "plot:p_b", label, name)
    assert plan.problem == sr.STALE_CHOICE and plan.node == ""
    assert sr.choice_problem(graph, ["T3:t3a"], "plot:p_3") == "" and sr.choice_problem(graph, ["T3:t3a"], sr.ALL) == ""


def test_one_plot_with_several_places_is_refused_in_one_sentence(graph):
    problem = sr.choice_problem(graph, ["T1:T", "T2:t2a"], "plot:p_a")
    assert "one place" in problem
    assert sr.choice_problem(graph, ["T1:T", "T2:t2a"], sr.ALL) == "", "every reader at several places is the usual step"


def test_a_plot_the_recipe_does_not_have_is_a_plain_problem_not_an_exception(recipe, graph):
    recipe["analysis_groups"]["g"]["plots"].pop("p_3")
    plan = sr.plan_for(recipe, graph, "T3:t3a", "plot:p_3", label, name)
    assert plan.problem and plan.node == ""


def test_the_choice_that_counts_is_all_unless_the_control_is_on_the_page(graph):
    """A control that left the page keeps its last value in the browser; that value must not act (R4 consequence)."""
    assert sr.effective_choice(graph, ["T3:t3a"], "plot:p_3") == "plot:p_3"
    assert sr.effective_choice(graph, ["T3:t3b"], "plot:p_b") == sr.ALL      # one reader: no control
    assert sr.effective_choice(graph, ["T3:t3a", "T1:T"], "plot:p_3") == sr.ALL     # two places: no control
    assert sr.effective_choice(None, ["T3:t3a"], "plot:p_3") == sr.ALL and sr.effective_choice(graph, [], "x") == sr.ALL
    assert sr.effective_choice(graph, ["T3:t3a"], None) == sr.ALL and sr.effective_choice(graph, ["T3:t3a"], "") == sr.ALL


def test_the_places_of_a_trial_are_the_chosen_ones_else_the_one_shown():
    assert sr.places_of_trial("T1:T", ["T2:t2a", "T2:t2a", "T3:t3a"]) == ("T2:t2a", "T3:t3a")
    assert sr.places_of_trial("T1:T", []) == ("T1:T",) and sr.places_of_trial(None, []) == ()
    assert sr.chosen_of("T1:T") == ["T1:T"] and sr.chosen_of(None) == [] and sr.chosen_of(["a", 3, "b"]) == ["a", "b"]


def test_the_plan_sees_the_places_the_audit_already_made(recipe):
    """A step already written for p_3 means the next step for p_3 goes to its own place: the shape is what `recipe_after` gives."""
    after = sr.recipe_after(recipe, [{"place": "T3:t3a", "for_plot": "p_3"}])
    assert after == with_place_for_one_plot(recipe, "p_3")[0]
    assert after is not recipe and sr.recipe_after(recipe, [{"place": "T1:T"}]) is recipe
    assert sr.recipe_after(recipe, [{"place": "T3:t3a", "for_plot": "no_such_plot"}]) == recipe


def test_two_plots_of_one_name_are_told_apart_in_the_choices_and_the_sentences(recipe, graph):
    plots = recipe["analysis_groups"]["g"]["plots"]
    plots["p_3"]["ui_label"] = plots["p_3b"]["ui_label"] = "Counts"
    names = plot_namer(recipe)
    options = sr.choices(graph, "T3:t3a", names)
    assert options["plot:p_3"] == "Only Counts (p_3)" and options["plot:p_3b"] == "Only Counts (p_3b)"
    assert "(2): Counts (p_3), Counts (p_3b)." in sr.plan_for(recipe, graph, "T3:t3a", sr.ALL, names, name).sentence
    one = sr.plan_for(recipe, graph, "T3:t3a", "plot:p_3", names, name).sentence
    assert one.startswith("Only Counts (p_3): ") and "Counts (p_3b) keep their table" in one


def test_a_plot_name_no_other_plot_has_is_its_label_as_written_even_when_a_table_has_it_too(recipe):
    plots = recipe["analysis_groups"]["g"]["plots"]
    plots["p_3"]["ui_label"] = recipe["data_schemas"]["T"]["ui_label"]
    assert plot_namer(recipe)("p_3") == recipe["data_schemas"]["T"]["ui_label"]


def test_a_plot_without_a_label_or_not_in_the_recipe_reads_as_its_id_in_words(recipe):
    recipe["analysis_groups"]["g"]["plots"]["p_3"].pop("ui_label", None)
    assert plot_namer(recipe)("p_3") == "p 3" and plot_namer(recipe)("no_such_plot") == "no such plot"
    assert plot_namer({})("p_3") == "p 3" and plot_namer(None)("p_3") == "p 3"


def test_the_text_files_of_an_export_give_the_name_with_the_id(recipe):
    plots = recipe["analysis_groups"]["g"]["plots"]
    plots["p_3"]["ui_label"] = plots["p_3b"]["ui_label"] = "Counts"
    assert [plot_name_with_id(recipe, p) for p in ("p_3", "p_3b", "gone")] == ["Counts (p_3)", "Counts (p_3b)", "gone (gone)"]


@pytest.mark.parametrize("plot", ["p_t", "p_a", "p_3", "p_3b", "p_b", "p_j"])
def test_the_audit_copy_and_home_ask_the_same_rule_for_the_place_of_a_step_for_one_plot(plot, recipe):
    """One rule, one place (D-1469): the place the audit copy writes the step at is the node `with_place_for_one_plot` names, and the one HOME says in its line."""
    from utils.audit_copy import add_step_for_plot, start_audit
    audit = start_audit(recipe, "00000001")
    place, _step_id = add_step_for_plot(audit, plot, {"action": "modif_filter", "column": "group", "op": "eq", "value": "A", "na": "remove"}, "a reason")
    shape, plan = with_place_for_one_plot(recipe, plot)
    assert place == plan.node
    home = sr.plan_for(recipe, build_graph(recipe), build_graph(recipe).plot_from(plot), f"plot:{plot}", label, name)
    assert home.problem == "" and home.node == plan.node
