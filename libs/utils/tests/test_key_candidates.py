"""The columns that may identify a row of a result table, read from the recipe (candidates only: `table_compare.compare` verifies them on the data).

Small recipe dictionaries show each rule and its edges; the demo recipe is read (never changed) to show the four kinds of table of the trials of
2026-11-22. The name and place of the key that a recipe author MAY declare are NOT decided (D-0489): the format, the spec and the checker do not know it,
so the library reads no recipe key for it: the caller gives the declared key as the argument `declared` (here, the tests give it directly).

# @deps
# consumes: libs/utils/src/utils/recipe_graph.py (key_candidates_for, key_candidate_sources), libs/utils/src/utils/recipe_loader.py
# doc: .claude/knowledge/decision_ledger.md (D-0485, D-0489)
# @end_deps
"""
from pathlib import Path

import pytest

from utils import action_names
from utils.recipe_graph import key_candidate_sources, key_candidates_for
from utils.recipe_loader import load_recipe

REPO = Path(__file__).resolve().parents[3]


def schema(*key_columns, other=("x",), **extra):
    fields = {name: {"type": "String", "is_entity_id": True} for name in key_columns}
    fields.update({name: {"type": "String"} for name in other})
    return {"source": {"type": "local_tsv", "path": "x.tsv"}, "input_fields": fields, **extra}


def recipe(entry_steps=None, tier2=None, ingredients=("Samples",), schema_key=("sample_id",)):
    """One joined table J; `tier2` (steps) is written as its named T2 `j_two` (D-1452), which the plot then reads."""
    raw = {"id": "r", "data_schemas": {"Samples": schema(*schema_key), "Other": schema()},
           "joins": {"J": {"from": list(ingredients), "tier1": {"steps": entry_steps or []},
                           **({"tier2": {"j_two": {"ui_label": "J2", "from": "J", "steps": tier2}}} if tier2 else {})}},
           "analysis_groups": {"g": {"ui_label": "g", "plots": {"p": {"ui_label": "p", "from": "j_two" if tier2 else "J"}}}}}
    return raw


def step(action, **args):
    return {"action": action, **args}


GROUP = step(action_names.GROUP_BY, by=["country", "year"], named_aggs={"n": "pl.col('sample_id').count()"})


def test_the_entity_key_of_the_ingredient_is_a_candidate_when_nothing_changes_the_columns():
    assert key_candidates_for(recipe(), "J") == [("sample_id",)]


def test_a_table_with_no_declared_key_and_no_group_by_has_no_candidate():
    assert key_candidates_for(recipe(schema_key=()), "J") == []


def test_the_group_columns_of_the_last_aggregation_come_before_the_entity_key():
    raw = recipe(entry_steps=[step(action_names.GROUP_BY, by=["sample_id", "country"], named_aggs={"n": "pl.col('gene').count()"})])
    assert key_candidates_for(raw, "J") == [("sample_id", "country"), ("sample_id",)]


def test_after_an_aggregation_the_entity_key_is_gone_unless_it_is_a_group_column():
    assert key_candidates_for(recipe(entry_steps=[GROUP]), "J") == [("country", "year")]


def test_the_last_aggregation_wins_and_a_tier_2_aggregation_counts():
    raw = recipe(entry_steps=[GROUP], tier2=[step(action_names.GROUP_BY, by=["country"], named_aggs={"n": "pl.col('n').sum()"})])
    assert key_candidates_for(raw, "j_two") == [("country",)]
    assert key_candidates_for(raw, "J") == [("country", "year")]          # the table itself is its T1: the named T2 is not read


def test_a_renamed_group_column_is_followed_to_its_new_name():
    raw = recipe(entry_steps=[GROUP], tier2=[step(action_names.RENAME, mapping={"year": "year_label"})])
    assert key_candidates_for(raw, "j_two") == [("country", "year_label")]


def test_a_dropped_or_unselected_key_column_is_not_offered():
    dropped = recipe(entry_steps=[GROUP], tier2=[step(action_names.DROP, columns=["year"])])
    assert key_candidates_for(dropped, "j_two") == []
    unselected = recipe(entry_steps=[step(action_names.SELECT, exprs=["country", "x"])])
    assert key_candidates_for(unselected, "J") == []
    kept = recipe(entry_steps=[step(action_names.SELECT, exprs=["sample_id", "x"])])
    assert key_candidates_for(kept, "J") == [("sample_id",)]


def test_a_step_the_walk_cannot_read_stops_the_offer_of_a_column_that_may_not_survive_it():
    unreadable = recipe(entry_steps=[step("polars_unpivot", on=["a"], index=["sample_id"])])
    assert key_candidates_for(unreadable, "J") == []                  # whether `sample_id` exists after it is not known: never guessed


def test_a_declared_key_comes_first_and_is_offered_whatever_the_steps_do():
    raw = recipe(entry_steps=[GROUP])
    assert key_candidates_for(raw, "J", declared=["country", "year", "extra"]) == [("country", "year", "extra"), ("country", "year")]
    raw = recipe(entry_steps=[step("polars_unpivot", on=["a"], index=["sample_id"])])
    assert key_candidates_for(raw, "J", declared=["sample_id", "measure"]) == [("sample_id", "measure")]


def test_a_declared_key_of_one_name_may_be_written_as_text():
    assert key_candidates_for(recipe(), "J", declared="sample_id") == [("sample_id",)]


def test_a_candidate_is_listed_once():
    assert key_candidates_for(recipe(), "J", declared=["sample_id"]) == [("sample_id",)]


def test_the_sources_say_where_each_candidate_comes_from():
    raw = recipe(entry_steps=[GROUP])
    assert key_candidate_sources(raw, "J", declared=["country"]) == [(("country",), "declared in the recipe"), (("country", "year"), "group-by columns of the last aggregation")]
    assert key_candidate_sources(recipe(), "J") == [(("sample_id",), "entity id declared on an ingredient")]


@pytest.mark.parametrize("bad", [[], [""], [1], {"a": 1}, 3, [["a"]]])
def test_a_wrongly_written_declared_key_is_refused_plainly_not_ignored(bad):
    with pytest.raises(ValueError, match="declared key"):
        key_candidates_for(recipe(), "J", declared=bad)


def test_a_schema_read_directly_gives_its_own_entity_key():
    raw = recipe()
    assert key_candidates_for(raw, "Samples") == [("sample_id",)]


def test_an_unknown_table_is_a_plain_key_error():
    with pytest.raises(KeyError, match="no table, join or named place"):
        key_candidates_for(recipe(), "Nope")


def test_the_recipe_is_not_changed():
    raw = recipe(entry_steps=[GROUP])
    import copy
    before = copy.deepcopy(raw)
    key_candidates_for(raw, "J", declared=["country"])
    assert raw == before


# ----------------------------------------------------------------------------------------------------- the demo recipe, read only


def test_nothing_in_a_recipe_is_read_as_a_declared_key():
    """The library reads no recipe key for the declared key (its name and place are not decided, D-0489): a body that holds a `result_key` is not read."""
    raw = recipe()
    raw["joins"]["J"]["result_key"] = ["x"]
    assert key_candidates_for(raw, "J") == [("sample_id",)]


def test_a_declared_key_given_as_none_means_none_declared():
    assert key_candidates_for(recipe(), "J", declared=None) == [("sample_id",)]


def test_the_entry_may_be_a_table_or_a_named_place_and_never_a_plot():
    """FROM-KEYWORD-FORMAT: the id is a table, a joined table or a named place (one name space, D-1463); a named T3 reads the whole chain (T1, its named T2, its own
    steps). A plot holds no steps (D-1426): its id is refused (the caller compares the place of its `from:`)."""
    raw = recipe(tier2=[step(action_names.SORT, by=["sample_id"], maintain_order=True)])
    raw["joins"]["J"]["tier3"] = {"j_three": {"ui_label": "J3", "from": "j_two", "steps": [step(action_names.DROP, columns=["sample_id"])]}}
    assert key_candidates_for(raw, "J") == [("sample_id",)] and key_candidates_for(raw, "j_two") == [("sample_id",)]
    assert key_candidates_for(raw, "j_three") == []
    with pytest.raises(KeyError):
        key_candidates_for(raw, "p")
