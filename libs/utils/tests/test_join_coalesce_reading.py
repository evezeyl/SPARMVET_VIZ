"""The join option `coalesce` is read as Polars does it (checked on the real Polars output, JOIN-COALESCE-READING)."""
import polars as pl
import pytest

from utils import action_names, step_effects as fx
from utils.plan_book import Plan

LEFT = pl.DataFrame({"k": [1, 2, 3], "x": [1, 2, 3], "y": [0, 0, 0]})
RIGHT_SAME = pl.DataFrame({"k": [2, 3, 4], "y": [1, 2, 3], "z": [5, 6, 7]})       # same key name; `y` clashes
RIGHT_OTHER = pl.DataFrame({"kk": [2, 3, 4], "y": [1, 2, 3], "z": [5, 6, 7]})     # other key name


def _plan(df):
    return Plan.of([(n, str(t)) for n, t in df.schema.items()])


def _step(right, how, coalesce="absent", suffix=None):
    step = {"action": action_names.JOIN, "right_ingredient": "B", "how": how}
    step.update({"on": "k"} if "k" in right.columns else {"left_on": "k", "right_on": "kk"})
    if coalesce != "absent":
        step["coalesce"] = coalesce
    if suffix:
        step["suffix"] = suffix
    return step


def _real_frame(right, how, coalesce, suffix):
    kw = {} if coalesce == "absent" else {"coalesce": coalesce}
    if suffix:
        kw["suffix"] = suffix
    on = {"on": "k"} if "k" in right.columns else {"left_on": "k", "right_on": "kk"}
    return LEFT.lazy().join(right.lazy(), how=how, **on, **kw).collect()


@pytest.mark.parametrize("how", ["left", "inner", "semi"])
@pytest.mark.parametrize("coalesce", ["absent", True, False])
@pytest.mark.parametrize("right", [RIGHT_SAME, RIGHT_OTHER], ids=["same_key_name", "other_key_name"])
@pytest.mark.parametrize("suffix", [None, "_r"])
def test_the_reading_gives_the_columns_polars_gives(how, coalesce, right, suffix):
    effect = fx.effect_of(_step(right, how, coalesce, suffix))
    assert effect.kind == fx.JOIN
    predicted = fx.predict(effect, _plan(LEFT), _plan(right))
    actual = _plan(_real_frame(right, how, coalesce, suffix))
    assert {p.name for p in predicted} == set(actual.names) and len(predicted) == len(actual.names)
    assert fx.agreement_problem(effect, predicted, _plan(LEFT), _plan(right), actual) is None


def test_false_keeps_the_right_key_as_a_column_of_its_own():
    effect = fx.effect_of(_step(RIGHT_SAME, "left", False))
    names = [p.name for p in fx.predict(effect, _plan(LEFT), _plan(RIGHT_SAME))]
    assert "k_right" in names and names.count("k") == 1
    effect = fx.effect_of(_step(RIGHT_OTHER, "left", False))
    assert "kk" in [p.name for p in fx.predict(effect, _plan(LEFT), _plan(RIGHT_OTHER))]


def test_true_and_absent_merge_the_keys():
    for coalesce in ("absent", True):
        effect = fx.effect_of(_step(RIGHT_SAME, "left", coalesce))
        assert effect.coalesce is True
        assert "k_right" not in [p.name for p in fx.predict(effect, _plan(LEFT), _plan(RIGHT_SAME))]


@pytest.mark.parametrize("value", ["yes", 1, ["k"]])
def test_a_coalesce_that_is_not_true_or_false_is_not_read(value):
    effect = fx.effect_of(_step(RIGHT_SAME, "left", value))
    assert effect.kind == fx.UNREAD and "coalesce" in effect.why


def test_a_full_join_stays_not_followed_whatever_coalesce_says():
    assert fx.effect_of(_step(RIGHT_SAME, "full", False)).kind == fx.UNREAD


def test_with_false_the_left_key_has_only_its_own_source_and_the_right_key_its_own():
    predicted = {p.name: p for p in fx.predict(fx.effect_of(_step(RIGHT_SAME, "left", False)), _plan(LEFT), _plan(RIGHT_SAME))}
    assert predicted["k"].sources == (fx.Source("left", "k"),)
    assert predicted["k_right"].sources == (fx.Source("right", "k"),) and predicted["k_right"].change == fx.CHANGE_SUFFIX
    merged = {p.name: p for p in fx.predict(fx.effect_of(_step(RIGHT_SAME, "left", True)), _plan(LEFT), _plan(RIGHT_SAME))}
    assert merged["k"].sources == (fx.Source("left", "k"), fx.Source("right", "k"))
