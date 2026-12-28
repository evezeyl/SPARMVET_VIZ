"""A join written with `how: cross` is refused by saying that the app cannot do it, not by asking for a key form (J05; words PROVISIONAL).

With a cross join there is no key to write, so "write either on, or left_on with right_on" misled. J16 (a join with the metadata is a left join) stays.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_check_cross_join.py -q
"""
import pytest

from utils.recipe_check import check_recipe
from test_recipe_check import CATALOGS, valid
from test_recipe_check_metadata_join import META, base


def of_the_join(raw, join):
    return [p for p in check_recipe(raw, "run", catalogs=CATALOGS).problems if p.path.startswith(f"joins.{join}.")]


def cross(raw, join, keys):
    step = raw["joins"][join]["tier1"]["steps"][0]
    step["how"] = "cross"
    if not keys:
        del step["on"]
    return raw


def assert_says_cross(found):
    said = [p for p in found if p.code == "J05"]
    assert len(said) == 1, found
    assert "cannot do a join of every line with every line (how: cross)" in said[0].message
    assert said[0].fix.startswith("join on a key instead")
    assert not any("left_on" in f"{p.message} {p.fix}" for p in found)


@pytest.mark.parametrize("keys", [False, True], ids=["no_key", "with_on"])
def test_a_cross_join_of_two_tables_is_refused_in_words_about_cross(keys):
    assert_says_cross(of_the_join(cross(valid(), "AB", keys), "AB"))


@pytest.mark.parametrize("keys", [False, True], ids=["no_key", "with_on"])
def test_a_cross_join_with_the_metadata_says_so_and_stays_refused_by_j16(keys):
    found = of_the_join(cross(base(), "AM", keys), "AM")
    assert_says_cross(found)
    assert [p.code for p in found if p.code == "J16"] == ["J16"]
    assert META in next(p.message for p in found if p.code == "J16")


def test_a_join_with_no_key_and_another_how_is_still_asked_for_a_key():
    raw = valid()
    del raw["joins"]["AB"]["tier1"]["steps"][0]["on"]
    assert [p.message for p in of_the_join(raw, "AB") if p.code == "J05"] == ["write either on, or left_on with right_on"]
