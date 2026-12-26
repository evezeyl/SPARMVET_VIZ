"""The words for the reader (headings, sentences, explanations of columns) are in the key of no stored table, tier or figure (D-2050, D-2063): for every shipped recipe, words written in
every place where a word can stand, the columns that hold the ids among them, leave every key as it was.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/utils/tests/test_column_words_in_no_key.py -q
"""
from copy import deepcopy
from pathlib import Path

import pytest

from utils.id_completion import declared_id_columns
from utils.recipe_tiers import is_audit_step, schema_bodies
from utils.table_keys import data_analysis_recipe_keys, load_data_analysis_recipe, loaded_from_resolved

ROOT = Path(__file__).resolve().parents[3]
RECIPES = sorted(p for folder in ("testing/recipes", "config/data_analysis_recipes") for p in (ROOT / folder).glob("*.yaml") if not p.name.endswith(".data.yaml"))


def _words(raw: dict) -> tuple:
    """A copy of the recipe with words in every step and every field, and how many of each were written."""
    raw, count = deepcopy(raw), {"steps": 0, "fields": 0, "ids": 0}
    for body in schema_bodies(raw).values():
        fields = body.get("input_fields") or {}
        for field in fields.values():
            field["description"] = "Words of a column."
            count["fields"] += 1
        count["ids"] += len(declared_id_columns(body))

    def walk(node):
        if isinstance(node, dict):
            for key, value in node.items():
                if key == "steps" and isinstance(value, list):
                    for step in value:
                        if isinstance(step, dict) and not is_audit_step(step):
                            step.update(ui_label="A heading", description="A sentence.", column_descriptions={"some_column": "An explanation."})
                            count["steps"] += 1
                else:
                    walk(value)
        elif isinstance(node, list):
            for item in node:
                walk(item)

    walk(raw)
    return raw, count


def _keys(loaded, raw):
    keys = data_analysis_recipe_keys(loaded_from_resolved(loaded, raw), {table: f"data of {table}" for table in schema_bodies(raw)})
    assert not keys.without_file
    return {**{f"T1 {k}": v for k, v in keys.tier1_keys.items()}, **{f"place {k}": v for k, v in keys.place_keys.items()},
            **{f"figure {k}": v for k, v in keys.plot_keys.items()}, "coarse": keys.coarse_tier1_key}


@pytest.mark.parametrize("path", RECIPES, ids=lambda p: p.stem)
def test_words_written_everywhere_change_no_key(path):
    loaded = load_data_analysis_recipe(path)
    written, count = _words(loaded.raw)
    assert count["fields"] and count["steps"], "no words were written: the test would prove nothing"
    before, after = _keys(loaded, deepcopy(loaded.raw)), _keys(loaded, written)
    assert [name for name in before if before[name] != after.get(name)] == [] and sorted(before) == sorted(after)


def test_the_recipes_hold_tables_with_ids_and_named_places():
    """What the test above must reach: a column that holds the ids (it enters the key by the completion of the ids) and keys of named places."""
    assert any(_words(load_data_analysis_recipe(p).raw)[1]["ids"] for p in RECIPES)
    assert any(name.startswith("place ") for p in RECIPES for name in _keys(load_data_analysis_recipe(p), load_data_analysis_recipe(p).raw))
