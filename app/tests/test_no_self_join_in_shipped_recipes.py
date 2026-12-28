"""No shipped recipe joins a table with itself or with a table it already holds (JOIN-SELF-1).

The assembler used to skip a first join step whose right table was the base table, without a message. That skip is
removed: a join runs as written. A shipped recipe that relied on the skip was a wrong recipe and was corrected
(the first step of AR1_MLST_Serotype_Virulence joined MLST with itself). This test keeps the shipped recipes free of
the pattern, so the checker advice J12 never fires on a recipe of the project.

The base table is the first name of the join's `from:`, and what a self-join is comes from `utils.join_keys.self_join`,
the same function the checker (J12) and the build ask. The two samples show that the scan finds one.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_no_self_join_in_shipped_recipes.py -q
"""
from pathlib import Path

import pytest

from utils import join_keys, recipe_tiers
from utils.recipe_loader import load_recipe

ROOT = Path(__file__).resolve().parents[2]
RECIPE_DIRS = [ROOT / "testing" / "recipes", ROOT / "assets" / "gallery_data"]


def _shipped_recipes():
    for base in RECIPE_DIRS:
        for path in sorted(base.rglob("*.yaml")):
            raw, _ = load_recipe(path)
            if isinstance(raw, dict) and isinstance(raw.get("joins"), dict):
                yield path, raw


def _join_step_lists(join):
    """(where, the steps before, the steps of the place): tier 1 first, then every named tier 2 and tier 3, which run on top of tier 1."""
    tier1 = recipe_tiers.step_list(join, "tier1")
    yield "tier1", [], tier1
    for tier in recipe_tiers.NAMED_TIERS:
        for name, place in recipe_tiers.named_places(join, tier).items():
            yield f"{tier}.{name}", tier1, recipe_tiers.step_list({"place": place}, "place")


def _join_steps(raw):
    """(where, the base table, the steps before, the step) for every step that joins a table."""
    for join_id, join in raw["joins"].items():
        base = join["from"][0]
        for where, before, steps in _join_step_lists(join):
            for index, step in enumerate(steps):
                if step.get("action") in join_keys.JOIN_ACTIONS:
                    yield f"{join_id}.{where}[{index + 1}]", base, before + steps[:index], step


def _self_joins(raw):
    return [where for where, base, before, step in _join_steps(raw) if join_keys.self_join(base, before, step) is not None]


def test_the_scan_finds_recipes_and_their_join_steps():
    recipes = list(_shipped_recipes())
    assert len(recipes) >= 5
    assert sum(len(list(_join_steps(raw))) for _, raw in recipes) >= 5, "the scan reads no join step, so it cannot find a self-join"


def _join(*steps, **more):
    return {"joins": {"J": {"from": ["A", "B"], "tier1": {"steps": list(steps)}, **more}}}


def _with(table):
    return {"action": "polars_join", "right_ingredient": table, "on": ["id"], "how": "left"}


@pytest.mark.parametrize("raw,found", [
    (_join(_with("A")), ["J.tier1[1]"]),                                             # with the first table
    (_join(_with("B"), {"action": "polars_sort", "by": ["id"]}, _with("B")), ["J.tier1[3]"]),      # with a table an earlier step joined
    (_join(_with("B"), tier2={"p": {"steps": [_with("A")]}}), ["J.tier2.p[1]"]),     # in a named place
    (_join(_with("B")), []),
], ids=["base", "already-held", "named-place", "none"])
def test_the_scan_finds_a_self_join(raw, found):
    assert _self_joins(raw) == found


@pytest.mark.parametrize("path,raw", list(_shipped_recipes()), ids=lambda v: v.name if isinstance(v, Path) else "")
def test_no_self_join_in_a_shipped_recipe(path, raw):
    assert _self_joins(raw) == [], f"{path.name}: a join step joins a table with a table that already holds it"
