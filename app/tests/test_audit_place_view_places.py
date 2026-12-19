"""The place reader on the places of the `from:` form (FROM-KEYWORD-FORMAT, slice S5): `app/modules/audit_place_view.py`.

Proved on `from_s5_recipes.raw()` (two tables, a join, two named T2, two named T3, plots on every kind of place; no data):
- `viewed` in Exploration: the data choice is resolved on the path of the open plot (`T2:<id>`, `T3:<id>`, `T1`, `T3` equal to the place a plot reads), a place that is not on that path
  (another plot's) shows NOTHING and says so, never another place;
- `viewed` in Audit: no place chosen shows the figure of the open plot (data of the place its `from:` names), a place chosen shows that place, a figure and a source file can be shown and are
  never a place for a step, a stale id is refused with a sentence, the second place is counted;
- two plots that read one named T3 give ONE identity of the view (a filter built on it is kept), another place gives another identity (D-1466, D-0311);
- `table_for` reads the table of the DATA place (a figure draws the place its `from:` names): the audited table where the audit reader answers, the original where it does not, the trial first;
  Exploration never asks the audit reader;
- `step_place_refusal`: a figure and a source file are refused, a place is not.

Mutation index (each seen failing): MUTATION P1 `viewed` Audit default shows the table of the plot's tab instead of the place its `from:` names; MUTATION P2 `view_identity` uses the plot id.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_audit_place_view_places.py -q
"""
import pytest

from app.modules import place_path
from app.modules.audit_place_view import (AUDIT, EXPLORATION, NOT_A_STEP_PLACE, Readers, STALE_CHOICE_NOTE, step_place_refusal, table_for, view_identity, viewed)
from app.tests import from_s5_recipes as recipes
from utils.lineage_data import lineage_of
from utils.plan_book import PlanBook
from utils.recipe_graph import build_graph

RAW = recipes.raw()
GRAPH = build_graph(RAW)
LINEAGE = lineage_of(RAW, PlanBook({}))


def explore(choice, plot):
    return viewed(EXPLORATION, choice, None, plot, [], GRAPH, LINEAGE)


def audit(chosen, plot="p_3"):
    return viewed(AUDIT, "T3", None, plot, chosen, GRAPH, LINEAGE)


def test_exploration_resolves_the_choice_on_the_path_of_the_open_plot():
    assert explore("T1", "p_3").place == "T1:T"
    assert explore("T2:t2a", "p_3").place == "T2:t2a" and explore("T2:t2a", "p_3").data_place == "T2:t2a"
    assert explore("T3:t3a", "p_3").place == "T3:t3a" and explore("T3:t3a", "p_3").shown_plot == "p_3"
    assert explore("T3", "p_a").place == "T2:t2a"                     # the plot reads a named T2: T3 equals it
    assert explore("T3", "p_t").place == "T1:T"                       # the plot reads a table: T3 equals it


def test_exploration_shows_nothing_for_a_place_that_is_not_on_the_path_of_the_plot():
    other = explore("T2:t2b", "p_3")                                   # t2b belongs to the plot p_b, not to p_3
    assert other.nothing_chosen and other.note == STALE_CHOICE_NOTE and other.place is None and other.table is None
    assert explore("T3", "p_3").nothing_chosen                          # p_3 reads a named T3: the choice is `T3:t3a`, not the bare `T3`
    assert explore("T3:t3b", "p_3").nothing_chosen


def test_a_plot_starts_on_t3_the_place_it_reads():
    for plot, expected in (("p_3", "T3:t3a"), ("p_3b", "T3:t3a"), ("p_b", "T3:t3b"), ("p_a", "T2:t2a"), ("p_t", "T1:T"), ("p_j", "T1:J")):
        shown = explore(place_path.start_choice(GRAPH, plot), plot)
        assert shown.data_place == expected and not shown.nothing_chosen, plot


def test_audit_with_no_place_chosen_shows_the_figure_of_the_open_plot():
    shown = audit([])
    assert shown.is_default and shown.place == "P:p_3" and shown.data_place == "T3:t3a" and shown.shown_plot == "p_3" and shown.table == "T"


def test_audit_a_chosen_place_is_shown_and_the_next_is_counted():
    shown = audit(["T2:t2a", "T3:t3a"])
    assert shown.place == "T2:t2a" and shown.tier == "T2" and shown.others == 1 and shown.from_open_plot is True
    assert audit(["T2:t2b"]).from_open_plot is False                   # a step written at t2b does not change the open figure of p_3


def test_audit_a_figure_and_a_source_file_can_be_shown_and_are_not_places_for_a_step():
    figure = audit(["P:p_3b"])
    assert figure.place == "P:p_3b" and figure.data_place == "T3:t3a" and figure.shown_plot == "p_3b" and figure.from_open_plot is False
    source = audit(["DS:T"])
    assert source.tier == "Source" and source.place == "DS:T"
    assert step_place_refusal("P:p_3b") == NOT_A_STEP_PLACE
    assert step_place_refusal("DS:T") is not None and step_place_refusal("T3:t3a") is None and step_place_refusal("T2:t2a") is None and step_place_refusal(None) is None


def test_audit_a_stale_place_is_refused_with_a_sentence_and_the_default_is_shown():
    shown = audit(["T3:gone"])
    assert shown.is_default and shown.refused and shown.refused[0][0] == "T3:gone" and "not a place of this recipe" in shown.refused[0][1]


def test_two_plots_that_read_one_named_t3_have_one_identity_and_another_place_another():
    first = view_identity(explore("T3:t3a", "p_3"), "r")
    second = view_identity(explore("T3:t3a", "p_3b"), "r")
    assert first == second
    assert view_identity(explore("T2:t2a", "p_3"), "r") != first
    assert view_identity(viewed(AUDIT, "T3", None, "p_3", ["T3:t3a"], GRAPH, LINEAGE), "r") != first            # another mode


class Calls:
    def __init__(self, audited=None, trial=None):
        self.asked = []
        self.audited, self.trial = audited or {}, trial or {}

    def readers(self):
        return Readers(source=lambda t: f"source {t}", place=lambda n: f"original {n}", audited_place=lambda n: self._ask("audited", n, self.audited),
                       committed_steps=1, trial_place=lambda n: self._ask("trial", n, self.trial))

    def _ask(self, kind, node, table):
        self.asked.append((kind, node))
        return table.get(node)


def test_table_for_reads_the_data_place_of_a_figure_and_the_audited_table_where_there_is_one():
    calls = Calls(audited={"T3:t3a": "audited t3a"})
    table, facts = table_for(audit([]), calls.readers())             # the figure of p_3 draws the named T3 t3a
    assert table == "audited t3a" and facts.state == "audited" and ("audited", "T3:t3a") in calls.asked
    other = Calls()
    table, facts = table_for(audit(["T2:t2b"]), other.readers())
    assert table == "original T2:t2b" and facts.state == "original"


def test_table_for_trial_wins_and_exploration_never_asks_the_audit():
    calls = Calls(audited={"T2:t2a": "audited"}, trial={"T2:t2a": "trial"})
    assert table_for(audit(["T2:t2a"]), calls.readers())[0] == "trial"
    calls = Calls(audited={"T2:t2a": "audited"})
    table, facts = table_for(explore("T2:t2a", "p_3"), calls.readers())
    assert table == "original T2:t2a" and facts.state == "original" and calls.asked == []
