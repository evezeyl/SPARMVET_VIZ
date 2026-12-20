"""S11 (D-0773): a recipe that declares the metadata table when no joined table lists it is refused: the metadata adds nothing.

Her rule (D-0773): in HOME a recipe is refused when it has no data table (S10), when a joined table lists the metadata without joining it (J17), and when the metadata is declared and
no joined table uses it (S11). This file covers S11 and its edges. The wording of the refusal is PROVISIONAL; the tests read the code, the path and the fix.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_check_metadata_unused.py -q
"""
import copy

from utils.recipe_check import check_recipe
from test_recipe_check import CATALOGS, valid

META = "metadata_schema"


def with_meta(raw, joined=False):
    raw[META] = copy.deepcopy(raw["data_schemas"]["B"])
    raw[META]["completion"] = {"marker": "metadata_not_in_original_data", "meaning": "no metadata for this entity"}
    if joined:
        join = raw["joins"]["AB"]
        join["from"].append(META)
        join["tier1"]["steps"].append({"action": "polars_join", "right_ingredient": META, "on": "id", "how": "left"})
    return raw


def codes(raw, profile="run"):
    return [p.code for p in check_recipe(raw, profile, catalogs=CATALOGS, home_gate=True).problems]


def s11(raw):
    return [p for p in check_recipe(raw, "run", catalogs=CATALOGS, home_gate=True).problems if p.code == "S11"]


def test_a_metadata_that_a_join_lists_and_joins_is_accepted():
    assert "S11" not in codes(with_meta(copy.deepcopy(valid()), joined=True))


def test_a_metadata_that_no_join_lists_is_refused_with_the_name_and_the_fix():
    found = s11(with_meta(copy.deepcopy(valid())))
    assert len(found) == 1 and found[0].path == META and found[0].severity == "E"
    assert "adds nothing" in found[0].message and "join it onto" in found[0].fix


def test_a_recipe_with_no_metadata_is_not_judged():
    assert "S11" not in codes(copy.deepcopy(valid()))


def test_a_recipe_with_no_joins_at_all_and_a_metadata_is_refused():
    raw = with_meta(copy.deepcopy(valid()))
    raw.pop("joins")
    raw["analysis_groups"]["g"]["plots"]["p"]["from"] = "A"
    assert len(s11(raw)) == 1


def test_the_metadata_with_no_data_table_is_s10_only_not_also_s11():
    raw = with_meta(copy.deepcopy(valid()))
    raw["data_schemas"] = {}
    assert "S10" in codes(raw) and "S11" not in codes(raw)


def test_a_metadata_listed_but_not_joined_is_j17_and_not_s11():
    raw = with_meta(copy.deepcopy(valid()))
    raw["joins"]["AB"]["from"].append(META)
    assert "J17" in codes(raw) and "S11" not in codes(raw)


def test_one_join_that_uses_the_metadata_is_enough_when_another_join_does_not():
    raw = with_meta(copy.deepcopy(valid()), joined=True)
    raw["joins"]["AB2"] = copy.deepcopy(raw["joins"]["AB"])
    raw["joins"]["AB2"]["from"] = ["A", "B"]
    raw["joins"]["AB2"]["tier1"]["steps"] = raw["joins"]["AB2"]["tier1"]["steps"][:1]
    assert "S11" not in codes(raw)


def test_a_malformed_joins_section_does_not_crash_the_check():
    raw = with_meta(copy.deepcopy(valid()))
    raw["joins"] = {"AB": "not a mapping"}
    assert "S11" in codes(raw)
    raw["joins"] = ["not", "a", "mapping"]
    assert "S11" in codes(raw)


def test_the_generic_check_does_not_apply_s11_only_home_gate_does():
    raw = with_meta(copy.deepcopy(valid()), joined=False)
    assert "S11" in codes(raw)
    assert "S11" not in [p.code for p in check_recipe(raw, "run", catalogs=CATALOGS).problems]
