"""Item 418: a type step (and a formula) that reads a date from text without a written format is refused at EVERY place of a recipe where steps can be written.

One recipe holds every such place: tier 1 of a table, of the metadata, of a look-up table and of a joined table, a named T2 and a named T3 of a table and of a joined table, and the place
"steps for this plot" of an audit recipe. A plot holds no steps (F06). A new kind of place in the specification fails `test_the_specification_holds_no_other_place`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_date_rule_at_every_step_place.py -q

# @deps
# consumes: libs/utils/src/utils/recipe_check.py, libs/utils/src/utils/recipe_spec.yaml, app/shared/catalogues.py
# @end_deps
"""
import copy

import pytest

from app.shared.catalogues import checker_catalogs
from utils import join_keys, step_effects
from utils.recipe_check import check_recipe, spec
from utils.recipe_factory import minimal_join, minimal_named_place, minimal_recipe, minimal_schema

CATALOGS = checker_catalogs()
# the steps every named place needs when it is not the one under test
FINE = {"action": "polars_drop_nulls", "subset": ["sample_id"]}

PLACES = {
    "tier 1 of a table": ("data_schemas", "A", "tier1"),
    "tier 1 of the metadata": ("metadata_schema", "tier1"),
    "tier 1 of a look-up table": ("additional_datasets_schemas", "L", "tier1"),
    "tier 1 of a joined table": ("joins", "J", "tier1"),
    "a named T2 of a table": ("data_schemas", "A", "tier2", "a2"),
    "a named T3 of a table": ("data_schemas", "A", "tier3", "a3"),
    "a named T2 of a joined table": ("joins", "J", "tier2", "j2"),
    "a named T3 of a joined table": ("joins", "J", "tier3", "j3"),
    "steps for this plot (audit recipe)": ("joins", "J", "tier3", "audit_for_p"),
}


def whole_recipe():
    def table(name, **places):
        return minimal_schema({"sample_id": "String", "word": "String"}, entity_key="sample_id", table_id=name, **places)

    metadata = minimal_schema({"sample_id": "String", "group": "String"}, entity_key="sample_id", table_id="metadata_schema")
    join = minimal_join(["A", "metadata_schema"],
                        [{"action": "polars_join", "right_ingredient": "metadata_schema", "on": ["sample_id"], "how": "left", "maintain_order": "left"}],
                        tier2={"j2": minimal_named_place("T2", "J", [FINE], "J two")}, tier3={"j3": minimal_named_place("T3", "j2", [FINE], "J three")})
    join["tier3"]["audit_for_p"] = {"ui_label": "Plot steps", "from": "j3", "steps": [FINE]}
    made = minimal_recipe("d", schemas={"A": table("A", tier2={"a2": minimal_named_place("T2", "A", [FINE], "A two")}, tier3={"a3": minimal_named_place("T3", "a2", [FINE], "A three")})},
                          joins={"J": join})
    made["metadata_schema"] = metadata
    made["additional_datasets_schemas"] = {"L": table("L")}
    made["info"]["audit_of"] = "original"
    return made


def steps_at(made, path):
    node = made
    for key in path:
        node = node[key]
    return node["steps"]


def found(made, code):
    result = check_recipe(made, "audit", file_stem="d", catalogs=CATALOGS)
    return [e.path for e in result.errors if e.code == code]


def written(path, step):
    made = copy.deepcopy(whole_recipe())
    steps_at(made, path).append(step)
    return made


def test_the_recipe_of_these_tests_has_no_error_of_the_rule():
    assert found(whole_recipe(), "ST18") == [] and found(whole_recipe(), "ST06") == []


@pytest.mark.parametrize("place", PLACES)
def test_a_type_step_from_text_to_a_date_is_refused_there(place):
    path = PLACES[place]
    made = written(path, {"action": "polars_cast", "columns": ["word" if path[0] != "metadata_schema" else "group"], "dtype": "Date"})
    assert found(made, "ST18") == [f"{'.'.join(path)}.steps[{len(steps_at(made, path))}].dtype"]


@pytest.mark.parametrize("place", PLACES)
def test_a_formula_that_reads_text_without_a_format_is_refused_there(place):
    path = PLACES[place]
    made = written(path, {"action": "polars_with_columns", "named_exprs": {"made": "pl.col('sample_id').str.to_date()"}})
    assert found(made, "ST06") == [f"{'.'.join(path)}.steps[{len(steps_at(made, path))}].named_exprs"]


@pytest.mark.parametrize("action", sorted(join_keys.ROW_STEPS))       # the whole set: a row step added later is covered
def test_the_column_types_are_followed_through_a_step_that_keeps_the_columns(action):
    assert step_effects.effect_of({"action": action}).kind == step_effects.KEEPS
    path = PLACES["tier 1 of a table"]
    made = written(path, {"action": action})
    steps_at(made, path).append({"action": "polars_cast", "columns": ["word"], "dtype": "Date"})
    assert found(made, "ST18") == [f"{'.'.join(path)}.steps[{len(steps_at(made, path))}].dtype"]


def test_the_specification_holds_no_other_place():
    assert spec()["elements"]["tiers"] == {"schema": ["tier1", "tier2", "tier3"], "join": ["tier1", "tier2", "tier3"]}
    assert spec()["named_places"] == {"tier2": "named_t2", "tier3": "named_t3"}
    holds_steps = {name for name, element in spec()["elements"].items() if any(key.get("kind") == "steps" for key in (element.get("keys") or {}).values())}
    assert holds_steps == {"tier", "named_t2", "named_t3"}
    # every key that leads to steps, also one that reuses an element that exists (a `tier1` on a plot, another section of tables)
    leading = {"schema", "join", "tier", "named_t2", "named_t3"}
    led_to = {(name, key, definition["element"]) for name, element in spec()["elements"].items()
              for key, definition in (element.get("keys") or {}).items() if definition.get("element") in leading}
    assert led_to == {("top", "data_schemas", "schema"), ("top", "additional_datasets_schemas", "schema"), ("top", "metadata_schema", "schema"), ("top", "joins", "join"),
                      ("schema", "tier1", "tier"), ("schema", "tier2", "named_t2"), ("schema", "tier3", "named_t3"),
                      ("join", "tier1", "tier"), ("join", "tier2", "named_t2"), ("join", "tier3", "named_t3")}
