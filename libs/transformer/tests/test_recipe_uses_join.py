"""The column names `utils.recipe_uses` foretells after a join, compared with what the app's own join actions give (Polars is the judge).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest libs/transformer/tests/test_recipe_uses_join.py -q

The used lists of BLUEPRINT and the lines in words of the steps rest on these names: a wrong name there is told to the maker of the recipe.
"""
import polars as pl
import pytest

import transformer.actions  # noqa: F401  (registers the actions)
from transformer.actions.base import AVAILABLE_WRANGLING_ACTIONS
from utils.recipe_uses import RecipeUses

LEFT = ["id", "g", "v"]
# (the joined table, the keys of the step): the same names, names that differ (the joined table also has a column named as the left key and one as a left column)
SAME = (["id", "g", "v", "w"], {"on": ["id"]})
OTHER = (["k", "id", "v", "w"], {"left_on": ["id"], "right_on": ["k"]})
COALESCE = [None, True, False]


def _cases():
    for name, table in (("same", SAME), ("other", OTHER)):
        for how in ("left", "inner", "right", "full", "semi", "anti"):
            for coalesce in [None] if how in ("semi", "anti") else COALESCE:
                for suffix in (None, "_m"):
                    yield f"{how} {name} coalesce={coalesce} suffix={suffix}", "polars_join", table, {"how": how, "maintain_order": "left_right"}, coalesce, suffix
    asof = {"same": (["id", "g", "v"], {"on": "id"}), "other": (["k", "id", "v"], {"left_on": "id", "right_on": "k"}),
            "same by": (["id", "g", "v"], {"on": "id", "by": ["g"]}), "other by": (["k", "h", "v"], {"left_on": "id", "right_on": "k", "by_left": ["g"], "by_right": ["h"]}),
            "on, by other": (["id", "h", "g"], {"on": "id", "by_left": ["g"], "by_right": ["h"]}), "other, by same": (["k", "g", "id"], {"left_on": "id", "right_on": "k", "by": ["g"]})}
    for name, table in asof.items():
        for coalesce in COALESCE:
            for suffix in (None, "_m"):
                yield f"asof {name} coalesce={coalesce} suffix={suffix}", "polars_join_asof", table, {"strategy": "backward"}, coalesce, suffix
    for suffix in (None, "_m"):
        yield f"join_where suffix={suffix}", "modif_join_where", (["id", "v", "w"], {"predicates": [f"pl.col('v') <= pl.col('v{suffix or '_right'}')"]}), {}, None, suffix


def _names_foretold(step, right):
    def table(columns):
        return {"input_fields": {c: {"original_name": c, "type": "Int64"} for c in columns}, "tier1": {"steps": []}}
    after = {"action": "polars_reverse"}
    raw = {"data_schemas": {"A": table(LEFT), "B": table(right)},
           "joins": {"J": {"from": ["A", "B"], "tier1": {"steps": [step, after]}}}}
    uses = RecipeUses(raw, ())
    assert not uses.problem, uses.problem
    known = uses.step_facts("T1:J")[1]
    assert known is not None and known.complete
    return sorted(known.names)


@pytest.mark.parametrize("name, action, table, more, coalesce, suffix", list(_cases()), ids=[c[0] for c in _cases()])
def test_the_names_after_a_join_are_those_the_join_gives(name, action, table, more, coalesce, suffix):
    right, keys = table
    step = {"action": action, "right_ingredient": "B", **keys, **more}
    if coalesce is not None:
        step["coalesce"] = coalesce
    if suffix is not None:
        step["suffix"] = suffix
    real = AVAILABLE_WRANGLING_ACTIONS[action](pl.LazyFrame({c: [1] for c in LEFT}), {**step, "__right_df__": pl.LazyFrame({c: [1] for c in right})}).collect()
    assert _names_foretold(step, right) == sorted(real.columns)
