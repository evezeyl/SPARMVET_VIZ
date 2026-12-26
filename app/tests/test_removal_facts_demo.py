"""The demo case of items 615 and 651: "plasmid name equals IncX1" at the PlasmidFinder table takes most samples out of the figure of plasmid counts, although that figure's own table has no sample id.
The expected numbers are computed here from the table itself, never typed in.

# @deps
# consumes: app/modules/audit_trial.py (try_step), app/modules/removal_facts.py, app/tests/test_audit_view.py (World)
# @end_deps
"""
import polars as pl

from app.modules.audit_trial import PlaceTrial
from app.tests.test_audit_view import RECIPE_ID, World

PLACE = "T1:PlasmidFinder_with_metadata"


def test_the_demo_condition_says_how_many_samples_leave_the_figure_and_how_many_lines_had_no_value(tmp_path):
    world = World(tmp_path)
    before = world.original_place(PLACE).collect()
    hits = before.filter(pl.col("plasmid_name").is_not_null())
    every = set(before["sample_id"].drop_nulls().to_list())
    with_x = set(hits.filter(pl.col("plasmid_name") == "IncX1")["sample_id"].to_list())
    with_other = set(hits.filter(pl.col("plasmid_name") != "IncX1")["sample_id"].to_list())
    empty = before["plasmid_name"].null_count()
    assert with_x and with_other - with_x and with_other & with_x and empty, "the demo must lose some samples and only some hits of others"
    # box unticked: a sample without the plasmid has no line left; box ticked: every sample stays, those with another hit lose it
    for na, gone, fewer, no_value in (("remove", every - with_x, with_x & with_other, empty), ("keep", set(), with_other, 0)):
        trial = PlaceTrial(world.orch, world.audit(), tmp_path / "audit_trial")
        node = world.node(place=PLACE, params={"column": "plasmid_name", "op": "eq", "value": "IncX1", "na": na, "dtype": "String"})
        result = trial.try_step(RECIPE_ID, [], [node], world.plans)
        assert result.error is None, na
        found = {f.plot: f for f in result.figures}["plasmid_by_country"]
        assert (found.why, found.column, found.before, found.after) == ("", "sample_id", len(every), len(every) - len(gone)), na
        assert set(found.gone) == gone and set(found.fewer) == fewer, na
        assert result.no_value == (("plasmid_name", no_value),), na
