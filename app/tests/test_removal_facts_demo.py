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
    kept = before.filter(pl.col("plasmid_name") == "IncX1")
    lines = lambda table: {row["sample_id"]: row["len"] for row in table.group_by("sample_id").len().iter_rows(named=True)}
    all_lines, left = lines(before), lines(kept)
    gone = tuple(sorted(i for i in all_lines if i not in left))
    fewer = tuple(sorted(i for i in left if left[i] < all_lines[i]))
    assert gone and fewer, "the demo must lose some samples and only some lines of others"
    trial = PlaceTrial(world.orch, world.audit(), tmp_path / "audit_trial")
    node = world.node(place=PLACE, params={"column": "plasmid_name", "op": "eq", "value": "IncX1", "na": "remove", "dtype": "String"})
    result = trial.try_step(RECIPE_ID, [], [node], world.plans)
    assert result.error is None
    facts = {f.plot: f for f in result.figures}
    found = facts["plasmid_by_country"]
    assert (found.why, found.column, found.before, found.after) == ("", "sample_id", len(all_lines), len(left))
    assert found.gone == gone and found.fewer == fewer
    assert result.no_value == (("plasmid_name", before["plasmid_name"].null_count()),) and before["plasmid_name"].null_count() > 0
