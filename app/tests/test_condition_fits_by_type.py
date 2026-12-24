"""A condition fits a place only when the column is there with the SAME type (`audit_place_view.condition_fits`; task CLINE-LOST-PROMISES, part E; the old `test_audit_place_view.py`, lines 364 and 382).

Promise (docstring of `condition_fits`): "the column must be there with the same type ... Returns (True, "") or (False, one plain sentence): the place is not in the lineage, its columns are not
known (the sentence says why), the column is not there, or it has another type (both types named)." A filter built on the table a user looks at is meant for another place only when the column
holds the same kind of value there; a number filter on a column that a step made text would compare the wrong things.

The case is the recipe of `from_s5_world` with one more step: a cast of `score` to text at the end of the steps of its named T3 `j3`. `score` is a whole number (Int64) at `T1:T`, `T1:J` and
`T2:j2` and text (String) at `T3:j3`. The lineage is the one HOME draws (`lineage_of` with the engine's plan, `plan_composer`): the types are the engine's own, not written by hand.

All tests pin the promise; none pins a sentence (they assert the column, the place and both types named).

Mutation index (each seen failing, see the handoff): CF1 the type is not compared; CF2 the type is compared with the wrong side (`found` against the column name); CF3 the type of the TABLE the caller
asks about is taken for the type at the place (the `columns` argument is ignored).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_condition_fits_by_type.py -q
"""
import dataclasses
import json

import polars as pl
import pytest

from app.modules.audit_place_view import condition_fits
from app.modules.plan_composer import compose_plan_book
from app.tests.from_s5_world import FromWorld
from utils.lineage_data import lineage_of
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

CAST_TO_TEXT = {"action": "polars_cast", "columns": ["score"], "dtype": "String"}
KEEP_FROM_3 = {"action": "modif_filter", "column": "score", "op": "ge", "value": 3, "na": "remove"}
DROP_SITE = {"action": "polars_drop", "columns": ["site"]}


@pytest.fixture()
def lineage(tmp_path):
    clear_data_analysis_recipe_cache()
    world = FromWorld(tmp_path / "world")
    path = world.data_analysis_recipes_dir / "tiny.yaml"
    text = path.read_text()
    old = json.dumps([KEEP_FROM_3, DROP_SITE])
    assert text.count(old) == 1
    path.write_text(text.replace(old, json.dumps([KEEP_FROM_3, DROP_SITE, CAST_TO_TEXT])))        # the named T3 j3: its own steps, then the cast to text
    clear_data_analysis_recipe_cache()
    loaded = load_data_analysis_recipe(path)
    yield lineage_of(loaded.raw, compose_plan_book(world.orch, "tiny", loaded))
    clear_data_analysis_recipe_cache()


def type_at(lineage, place: str, column: str) -> str:
    return dict(lineage.node(place).columns)[column]


def test_the_premise_the_same_column_holds_a_number_at_one_place_and_text_at_another(lineage):
    assert [type_at(lineage, place, "score") for place in ("T1:T", "T1:J", "T2:j2")] == ["Int64"] * 3
    assert type_at(lineage, "T3:j3", "score") == "String", "the cast of the named T3"


def test_a_condition_built_on_a_number_fits_the_places_where_the_column_is_a_number(lineage):
    for place in ("T1:T", "T1:J", "T2:j2"):
        assert condition_fits(place, "score", "Int64", lineage) == (True, ""), place


def test_a_condition_built_on_a_number_does_not_fit_the_places_where_the_column_is_text_and_both_types_are_named(lineage):
    fits, why = condition_fits("T3:j3", "score", "Int64", lineage)
    assert fits is False and "score" in why and "String" in why and "Int64" in why and "T3: Score at least 3 without site" in why, why


def test_the_other_way_round_a_condition_built_on_text_does_not_fit_the_places_where_the_column_is_a_number(lineage):
    assert condition_fits("T3:j3", "score", "String", lineage) == (True, "")
    fits, why = condition_fits("T1:T", "score", "String", lineage)
    assert fits is False and "Int64" in why and "String" in why


def test_the_type_may_be_given_as_the_type_itself_and_not_only_as_the_text_the_engine_prints(lineage):
    assert condition_fits("T1:T", "score", pl.Int64, lineage) == (True, "")
    assert condition_fits("T3:j3", "score", pl.String, lineage) == (True, "")
    assert condition_fits("T3:j3", "score", pl.Int64, lineage)[0] is False


def test_a_column_that_is_not_there_is_refused_naming_the_column_and_the_place(lineage):
    fits, why = condition_fits("T1:M", "score", "Int64", lineage)
    assert fits is False and "score" in why and "M" in why, "M has no score"
    fits, why = condition_fits("T3:j3", "site", "String", lineage)
    assert fits is False and "site" in why, "j3 drops the column site"


def test_an_empty_name_of_a_column_and_a_place_that_is_not_in_the_lineage_are_refused_and_never_fit(lineage):
    assert condition_fits("T1:T", "", "Int64", lineage)[0] is False
    fits, why = condition_fits("T1:Nothing", "score", "Int64", lineage)
    assert fits is False and "T1:Nothing" in why


def test_a_place_whose_columns_the_engine_could_not_give_is_never_a_fit(lineage):
    unknown = dataclasses.replace(lineage, nodes=tuple(dataclasses.replace(n, columns=None, columns_note="the engine failed here") if n.id == "T1:T" else n for n in lineage.nodes))
    fits, why = condition_fits("T1:T", "score", "Int64", unknown)
    assert fits is False and "the engine failed here" in why, "the reason is said, a type never guessed"
    assert condition_fits("T1:J", "score", "Int64", unknown) == (True, ""), "the other places are judged as before"


def test_the_columns_of_the_table_as_the_steps_have_left_it_decide_when_they_are_given(lineage):
    """The caller gives `columns` when audit steps exist: an applied cast or drop is not in the plan of the original. The given columns win over the plan."""
    after_a_cast = [("sample_id", "String"), ("score", "String")]
    assert condition_fits("T1:T", "score", "String", lineage, after_a_cast) == (True, ""), "the plan says Int64; the table as the steps left it says String"
    fits, why = condition_fits("T1:T", "score", "Int64", lineage, after_a_cast)
    assert fits is False and "String" in why and "Int64" in why
    dropped = [("sample_id", "String")]
    assert condition_fits("T1:T", "score", "Int64", lineage, dropped)[0] is False, "an applied drop took the column away: it does not fit, though the plan still has it"
    assert condition_fits("T1:T", "score", "Int64", lineage, [])[0] is False, "a table with no column: nothing fits"
