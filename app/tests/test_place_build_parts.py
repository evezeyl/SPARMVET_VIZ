"""FROM-KEYWORD-FORMAT S2: the stored names and the build parts of named T2 and named T3 places (`app/shared/build.py`).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_place_build_parts.py -q
"""
from __future__ import annotations

from pathlib import Path

import pytest

from app.shared import build
from utils.errors import DataAnalysisRecipeError

STEP = {"action": "polars_head", "n": 3}


def _raw() -> dict:
    return {"data_engine": "python-polars",
            "data_schemas": {"T": {"tier1": {"steps": []},
                                   "tier2": {"a": {"ui_label": "A", "from": "T", "why": "w", "steps": [STEP]}},
                                   "tier3": {"q": {"ui_label": "Q", "from": "a", "steps": [STEP]}, "bad": {"ui_label": "B", "from": "T", "steps": [STEP]}}}},
            "analysis_groups": {}}


def test_the_stored_names_of_a_named_t2_and_a_named_t3():
    t1 = Path("d/r@T.parquet")
    assert build.tier2_path_for(t1, "a") == Path("d/r@T__T2_a.parquet")
    assert build.tier3_path_for(Path("d"), "r", "T", "q") == Path("d/r@T__T3_q.parquet")


@pytest.mark.parametrize("bad", ["", "a@b", "a/b", "a\\b", "a.b"])
def test_an_id_that_cannot_name_a_file_is_refused_in_words(bad):
    with pytest.raises(ValueError, match="cannot be used to name a stored table"):
        build.tier2_path_for(Path("d/r@T.parquet"), bad)
    with pytest.raises(ValueError):
        build.tier3_path_for(Path("d"), "r", "T", bad)


def test_tier2_parts_reads_the_engine_and_the_steps_and_ignores_label_why_and_from():
    engine, steps = build.tier2_parts(_raw(), "a")
    assert steps == [STEP] and engine is not None


def test_tier3_parts_reads_the_named_t2_it_reads():
    place, source, engine, steps = build.tier3_parts("r", _raw(), "q")
    assert source == "a" and steps == [STEP] and place["ui_label"] == "Q"


def test_a_named_t3_that_does_not_read_a_named_t2_is_refused_in_plain_words():
    with pytest.raises(DataAnalysisRecipeError, match="not a named T2"):
        build.tier3_parts("r", _raw(), "bad")


def test_a_place_the_recipe_does_not_have_is_refused():
    with pytest.raises(DataAnalysisRecipeError, match="no named T2 'zz'"):
        build.tier2_parts(_raw(), "zz")
    with pytest.raises(DataAnalysisRecipeError, match="no named T3 'a'"):
        build.tier3_parts("r", _raw(), "a")                 # `a` is a named T2, not a named T3
