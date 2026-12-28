"""S13 (D-1878): the metadata names its id column (`is_entity_id: true`). Data tables and look-ups without an id column stay allowed.

The wording of the refusal is PROVISIONAL; the tests read the code, the path and the fix.
Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_recipe_check_metadata_id.py -q
"""
import copy

from utils.recipe_check import check_recipe
from test_recipe_check import CATALOGS, valid
from test_recipe_check_metadata_declared import META, with_meta


def s13(raw, **kwargs):
    return [p for p in check_recipe(raw, "run", catalogs=CATALOGS, **kwargs).problems if p.code == "S13"]


def marked(raw):
    fields = raw[META]["input_fields"]
    first = next(iter(fields))
    fields[first] = {**fields[first], "is_entity_id": True}
    return raw


def unmarked(raw):
    for field in raw[META]["input_fields"].values():
        field.pop("is_entity_id", None)
    raw[META].pop("completion", None)
    return raw


def test_metadata_with_no_id_column_is_refused_in_one_line_that_names_the_table_and_what_to_write():
    for home_gate in (False, True):
        (problem,) = s13(unmarked(with_meta(copy.deepcopy(valid()))), home_gate=home_gate)
        assert problem.path == META and problem.severity == "E"
        assert "metadata_schema" in problem.message and "is_entity_id: true" in problem.fix and "\n" not in problem.message + problem.fix


def test_a_marked_metadata_is_accepted_also_with_two_marked_fields():
    raw = marked(with_meta(copy.deepcopy(valid())))
    assert s13(raw) == []
    fields = raw[META]["input_fields"]
    for name in fields:
        fields[name] = {**fields[name], "is_entity_id": True}
    assert s13(raw) == []


def test_data_tables_without_an_id_column_stay_allowed_and_a_recipe_without_metadata_is_not_judged():
    raw = marked(with_meta(copy.deepcopy(valid())))
    for schema in raw["data_schemas"].values():
        for field in schema["input_fields"].values():
            field.pop("is_entity_id", None)
        schema.pop("completion", None)
    assert s13(raw) == [] and s13(copy.deepcopy(valid())) == []
