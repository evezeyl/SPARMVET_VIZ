"""The step number of an error is the step that is wrong, also when a LATER step is the first to read the column names.

The real build with real actions: a `polars_select` that names a missing column, then a `modif_filter`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_step_at_fault_through_build.py -q
"""
import polars as pl
import pytest

from app.blueprint.preview_service import Place, PreviewService
from app.tests.blueprint_recipe_fixture import CLEAN, DROP_NOPE, JOIN_META, KEEP_ALL, SORT_IDS
from app.tests.test_blueprint_preview_service import _fresh_cache, quiet, session_of  # noqa: F401 - the fixture empties the recipe cache
from app.tests.test_build_failure_names import World
from transformer import data_wrangler
from transformer.data_assembler import DataAssembler
from utils.errors import IngestionError, TransformationError

DATA = "sample_id\tgroup\tscore\ns1\tA\t1\n"
BAD = {"action": "polars_select", "exprs": ["sample_id", "nope"]}
NEXT = {"action": "modif_filter", "column": "sample_id", "op": "ne", "value": "never", "na": "keep"}
SELF_JOIN = {"action": "polars_join", "right_ingredient": "T", "on": ["sample_id"], "how": "left", "maintain_order": "left_right"}


def said(tmp_path, tier="tier1", **steps) -> str:
    world = World(tmp_path, data=DATA, **steps)
    with pytest.raises((TransformationError, IngestionError)) as raised:
        quiet(getattr(world, tier))
    return str(raised.value)


@pytest.mark.parametrize("tier, steps, number", [
    ("tier1", dict(t1=[BAD, NEXT]), 1),
    ("tier1", dict(t1=[NEXT, BAD, NEXT, NEXT]), 2),
    ("tier1", dict(c1=[BAD, NEXT]), 1),
    ("tier1", dict(c1=[BAD, SELF_JOIN]), 1),
    ("tier2", dict(c2=[BAD, NEXT]), 1),
    ("tier3", dict(p3=[BAD, NEXT]), 1),
], ids=["source table", "source table, the second step", "join", "join, read by a join step", "tier 2", "tier 3"])
def test_the_wrong_step_is_numbered(tmp_path, tier, steps, number):
    text = said(tmp_path, tier, **steps)
    assert f"step {number} ('polars_select') failed: " in text, text
    assert "modif_filter') failed" not in text and "polars_join') failed" not in text, text


@pytest.mark.parametrize("join_steps", [[], [NEXT], [SELF_JOIN]], ids=["no step", "a step reads the names", "a join reads the names"])
def test_a_wrong_step_of_a_table_that_a_join_reads_names_the_table(tmp_path, join_steps):
    """The join step is not blamed for the fault of the table it reads."""
    text = said(tmp_path, t1=[BAD], c1=join_steps)
    assert "T1: T cannot be built: step 1 ('polars_select') failed: " in text, text
    assert "modif_filter" not in text and "polars_join" not in text, text


def test_a_broken_table_that_is_joined_gets_no_number_from_the_engine():
    """The engine alone cannot name the step of a table it was handed: it says so and prints no number."""
    good = pl.LazyFrame({"sample_id": ["a"]})
    broken = pl.LazyFrame({"sample_id": ["a"]}).select("sample_id", "nope")
    assembler = DataAssembler({"left": good, "right": broken}, recipe_id="r", join_id="j")
    with pytest.raises(TransformationError) as raised:
        quiet(assembler.assemble, [{**SELF_JOIN, "right_ingredient": "right"}])
    text = str(raised.value)
    assert "step 1" not in text and "nope" in text, text


@pytest.mark.parametrize("steps", [dict(CLEAN, t1=[DROP_NOPE]), dict(CLEAN, t1=[DROP_NOPE], c1=[JOIN_META, SORT_IDS])], ids=["join step", "two join steps"])
def test_blueprint_names_the_table_and_step_too(tmp_path, steps):
    service = PreviewService(session_of(tmp_path, steps))
    text = quiet(service.preview, Place("C", 1)).text
    assert "step 1 ('polars_drop') failed: " in text and "polars_join') failed" not in text, text


def test_a_build_that_works_never_looks_for_a_failing_step(tmp_path, monkeypatch):
    def never(*args, **kwargs):
        raise AssertionError("asked for a build that works")

    monkeypatch.setattr(data_wrangler, "computed_failure", never)
    monkeypatch.setattr(data_wrangler, "first_failing_step", never)
    monkeypatch.setattr("app.modules.orchestrator.computed_failure", never)
    world = World(tmp_path, data=DATA, t1=[KEEP_ALL, NEXT], c1=[NEXT, SELF_JOIN], c2=[NEXT], p3=[NEXT])
    for tier in (world.tier1, world.tier2, world.tier3):
        assert quiet(tier).collect().height == 1
