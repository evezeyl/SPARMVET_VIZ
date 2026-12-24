"""The places of a plot and HOME's data choice in the `from:` form (S5, study sections A.5, 9.1; D-1461, D-1471, 259.5a).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_place_path.py -q
"""
import pytest

from app.modules import place_path
from app.modules.place_path import SRC, T1, T3_EQUAL, choices, is_choice, path_of, plot_path, resolve, start_choice, table_choices
from app.tests.from_s5_recipes import raw
from utils.recipe_graph import build_graph


@pytest.fixture()
def recipe():
    r = raw()
    return r, build_graph(r)


def values(items):
    return [c.value for c in items]


def test_the_path_of_a_plot_is_its_table_t1_then_the_places_it_reads(recipe):
    _, g = recipe
    assert plot_path(g, "p_t") == ["T1:T"]
    assert plot_path(g, "p_a") == ["T1:T", "T2:t2a"]
    assert plot_path(g, "p_3") == ["T1:T", "T2:t2a", "T3:t3a"]
    assert plot_path(g, "p_j") == ["T1:J"]          # the join's own T1; the tables it reads are not places of the join


def test_a_sibling_place_is_not_on_the_path(recipe):
    _, g = recipe
    assert "T2:t2b" not in plot_path(g, "p_3")
    assert path_of(g, "P:p_b") == ["T1:T", "T2:t2b", "T3:t3b"]


def test_a_plot_that_reads_a_named_t3_starts_on_that_t3_and_has_no_extra_t3_entry(recipe):
    r, g = recipe
    items = choices(g, r, "p_3")
    assert values(items) == [SRC, T1, "T2:t2a", "T3:t3a"]
    assert start_choice(g, "p_3") == "T3:t3a"
    assert [c.text for c in items] == ["Source", "T1", "T2: Group A only", "T3: First three of A"]
    assert [c.hover for c in items] == ["", "T", "T2:t2a", "T3:t3a"]            # the id on hover (D-1471)


def test_a_plot_that_reads_a_named_t2_starts_on_a_t3_that_equals_it(recipe):
    r, g = recipe
    items = choices(g, r, "p_a")
    assert values(items) == [SRC, T1, "T2:t2a", T3_EQUAL]
    assert start_choice(g, "p_a") == T3_EQUAL
    assert items[-1].text == "T3 = T2: Group A only" and items[-1].equals == "T2:t2a"


def test_a_plot_that_reads_a_table_starts_on_a_t3_that_equals_its_t1(recipe):
    r, g = recipe
    items = choices(g, r, "p_t")
    assert values(items) == [SRC, T1, T3_EQUAL]
    assert items[-1].text == "T3 = T1" and items[-1].equals == "T1:T"
    assert start_choice(g, "p_t") == T3_EQUAL


def test_two_plots_on_one_named_t3_get_the_same_choices(recipe):
    r, g = recipe
    assert choices(g, r, "p_3") == choices(g, r, "p_3b")


def test_resolve_gives_the_node_of_each_entry(recipe):
    _, g = recipe
    assert resolve(g, "p_3", None, SRC) is None
    assert resolve(g, "p_3", None, T1) == "T1:T"
    assert resolve(g, "p_3", None, "T2:t2a") == "T2:t2a"
    assert resolve(g, "p_3", None, "T3:t3a") == "T3:t3a"
    assert resolve(g, "p_a", None, T3_EQUAL) == "T2:t2a"
    assert resolve(g, "p_t", None, T3_EQUAL) == "T1:T"
    assert resolve(g, "p_j", None, T1) == "T1:J"


def test_resolve_refuses_a_place_that_is_not_on_the_path_and_a_stale_value(recipe):
    _, g = recipe
    assert resolve(g, "p_3", None, "T2:t2b") is None            # another branch of the table
    assert resolve(g, "p_3", None, "T3:gone") is None           # a place the recipe does not have (a change of recipe)
    assert resolve(g, "p_3", None, "T2") is None                # the old value of the data choice
    assert resolve(g, "p_3", None, T3_EQUAL) is None            # the T3 that equals a place exists only where the plot reads a table or a named T2
    assert resolve(g, "p_gone", None, T1) is None


def test_the_old_values_of_the_data_choice_are_not_choices():
    assert not is_choice("T2") and not is_choice(None) and not is_choice("T2:")
    assert is_choice("T2:x") and is_choice("T3") and is_choice("SRC")


def test_a_picked_table_offers_all_its_places(recipe):
    r, g = recipe
    assert values(table_choices(g, r, "T")) == [SRC, T1, "T2:t2a", "T2:t2b", "T3:t3a", "T3:t3b"]
    assert values(table_choices(g, r, "U")) == [SRC, T1]
    assert resolve(g, None, "T", "T3:t3b") == "T3:t3b"
    assert resolve(g, None, "U", "T2:t2a") is None
    assert resolve(g, None, "T", T3_EQUAL) is None


def test_a_named_place_without_ui_label_is_shown_by_its_id_never_by_an_invented_name(recipe):
    r, _ = recipe
    del r["data_schemas"]["T"]["tier2"]["t2a"]["ui_label"]
    g = build_graph(r)
    assert place_path.place_text(g, r, "T2:t2a") == "T2: t2a"


def test_a_place_tag_names_the_place_the_step_is_at_with_its_ui_label(recipe):
    """Walk W2: the tag beside an active filter said "T3" for a step written at a T2. It is the place the step is at, in the form of the data choice."""
    r, g = recipe
    assert place_path.place_text_with_table(g, r, "T2:t2a") == "T2: Group A only (of T)"
    assert place_path.place_text_with_table(g, r, "T3:t3a") == "T3: First three of A (of T)"
    assert place_path.place_text_with_table(g, r, "T1:T").startswith("T1: ")        # a tier 1 names its table, there is none around it
    assert place_path.place_text_with_table(g, r, "T2:gone") == "T2:gone"            # a stale id is named by itself, never by another place


def _picked(t2=("t2a", "t2b"), t3=("t3a", "t3b")):
    """The choices of the picked table T, with only the named T2 and named T3 asked for (every T3 kept here reads a T2 that is kept)."""
    r = raw()
    table_t = r["data_schemas"]["T"]
    table_t["tier2"] = {k: v for k, v in table_t["tier2"].items() if k in t2}
    table_t["tier3"] = {k: {**v, "from": t2[0]} for k, v in table_t["tier3"].items() if k in t3} if t2 else {}
    for plot in r["analysis_groups"]["g"]["plots"].values():
        plot["from"] = "T"
    return table_choices(build_graph(r), r, "T")


@pytest.mark.parametrize("carried", [T3_EQUAL, "T3:of_another_table", "PS:of_another_table"])
@pytest.mark.parametrize("t2, t3, expected", [
    (("t2a", "t2b"), ("t3a",), "T3:t3a"),          # exactly one named T3
    (("t2a",), (), "T2:t2a"),                      # no named T3, exactly one named T2
    (("t2a", "t2b"), (), T1),                      # no named T3, two named T2
    ((), (), T1),                                  # no named place
    (("t2a",), ("t3a", "t3b"), "T2:t2a"),          # two named T3: not one, so the single named T2
    (("t2a", "t2b"), ("t3a", "t3b"), T1),          # two named T3 and two named T2
])
def test_a_carried_t3_goes_to_the_only_named_t3_else_the_only_named_t2_else_t1(carried, t2, t3, expected):
    """D-1699. MUTATION: `fallback_of_table` always returns T1; or takes the first of several places."""
    assert place_path.fallback_of_table(_picked(t2, t3), carried) == expected


@pytest.mark.parametrize("carried", [SRC, T1, "T2:of_another_table"])
def test_a_carried_choice_that_is_not_a_t3_still_goes_to_t1(carried):
    assert place_path.fallback_of_table(_picked(("t2a",), ("t3a",)), carried) == T1
