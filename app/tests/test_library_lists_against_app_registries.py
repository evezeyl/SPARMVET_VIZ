"""Tests that need the app layer (the registries, HOME's gate), moved out of libs/utils/tests (task LIB-TESTS-APP-IMPORTS).

A library test must not import `app` (Clear Lines, `rules_runtime_environment.md` section 4). These checks compare a `libs/utils` list with
what the app reads from the registries (`app.shared.catalogues`) or with HOME's gate (`app.shared.gate`), so they belong to the app.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_library_lists_against_app_registries.py -q
"""
from app.shared.gate import SHOWN_ADVICES
from utils import action_names, join_keys, step_effects as fx


def registered_actions():
    # the public reader of the registered actions is the checker's catalogue (libs/utils has none of its own; it must not import the transformer)
    from app.shared.catalogues import checker_catalogs
    return sorted(checker_catalogs()["actions"])


ARGUMENTS = {"columns": ["x"], "mapping": {"x": "y"}, "exprs": ["x"], "named_exprs": {"x": "pl.col('x')"}, "by": ["x"], "named_aggs": {"y": "pl.col('x').sum()"},
             "right_ingredient": "B", "on": "x", "how": "left", "dtype": "String"}


def test_every_registered_action_outside_the_readings_is_unread():
    # the list of readings is the ONE source: an action that effect_of read without being listed (a mutant that reads polars_explode) fails here
    actions = registered_actions()
    assert len(actions) > 30 and set(fx.READINGS) <= set(actions) and set(join_keys.ROW_STEPS) <= set(actions)
    for action in actions:
        effect = fx.effect_of({"action": action, **ARGUMENTS})
        if action in join_keys.ROW_STEPS:
            assert effect.kind == fx.KEEPS, action
        elif action in fx.READINGS:
            assert effect.kind not in (fx.UNREAD, fx.KEEPS), action
        else:
            assert effect.kind == fx.UNREAD and effect.why, action


def test_every_listed_reading_has_a_reading_and_the_list_names_no_unregistered_action():
    # the other way: a reading added to the list without code (or a name that is no registered action) is found here
    assert set(fx.READINGS) <= set(registered_actions())
    for action, arguments in fx.READINGS.items():
        step = {"action": action, **{key: ARGUMENTS[key] for key in arguments if key in ARGUMENTS}}
        assert fx.effect_of(step).kind not in (fx.UNREAD, fx.KEEPS), action


def engine_join_kinds():
    from app.shared.catalogues import checker_catalogs
    return list(checker_catalogs()["actions"][action_names.JOIN]["params"]["how"]["options"])


def test_every_kind_the_engines_join_accepts_is_in_exactly_one_of_the_two_lists():
    kinds = engine_join_kinds()
    assert {"inner", "left", "right", "full", "semi", "anti", "cross"} <= set(kinds)       # the scan reads the real list
    for kind in kinds:
        assert (kind in fx.FOLLOWED_JOINS) != (kind in fx.NOT_YET_FOLLOWED_JOINS), kind
    assert set(fx.FOLLOWED_JOINS) | set(fx.NOT_YET_FOLLOWED_JOINS) <= set(kinds)         # and the lists name no kind the engine does not have


def test_the_behaviour_follows_the_lists_for_every_kind_and_an_unknown_kind_is_not_followed():
    for kind in engine_join_kinds() + ["banana", None]:
        effect = fx.effect_of({"action": action_names.JOIN, "right_ingredient": "B", "on": "k", "how": kind})
        followed = kind in fx.FOLLOWED_JOINS
        assert (effect.kind == fx.JOIN) is followed and (fx.not_yet_followed(effect) is None) is followed, kind


def test_the_sum_advice_is_shown_to_the_author():
    assert "ST15" in SHOWN_ADVICES


def test_the_ties_advice_is_shown_to_the_author():
    assert "ST14" in SHOWN_ADVICES
