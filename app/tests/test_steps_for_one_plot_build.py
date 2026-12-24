"""The place "steps for this plot" (D-1514, D-1612) is built, stored and served by HOME's engine: `app/shared/build.py`, `app/modules/orchestrator.py`, `app/modules/name_budget.py`.

A shared named T3 holds a mean per group; two plots read it and one of them has audit steps of its own after it. Proved, with every number against the same steps written directly in Polars:
the plot with its own place reads the mean of the shared T3 with its removal after it (the mean is not computed again, D-1520), the other plot's table, key and stored file are unchanged;
a step that leaves no row gives an empty table with its columns; a missing value is kept or removed as `na` says; a change of the own steps rebuilds that plot only, a change of the shared T3
rebuilds both; a place that is gone leaves no file; an error names the plot and the place.

The recipes here are written to a file, which the app's recipe check refuses (AU05, only a session holds such a place): the engine is tested alone, so that the stored file is tested too.
The audit copy handed in is tested in `test_steps_for_one_plot_audit.py`.

Mutation index (each seen failing): MUTATION B1 the place reads the named T2 instead of the named T3; MUTATION B2 it is stored under the name of a named T3; MUTATION B3 its key is made from the
Tier 2 key; MUTATION B4 a place that is gone keeps its file; MUTATION B5 the first build after a change of Tier 1 keeps its file; MUTATION B6 the error text does not know the place; MUTATION B7 the plot is drawn from the shared T3.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_steps_for_one_plot_build.py -q
"""
import copy
import hashlib

import polars as pl
import pytest
import yaml

from app.modules.orchestrator import plot_read_error_text
from app.shared.build import draw_plot, named_place_path_for, plot_steps_path_for, tier1_path_for, tier2_path_for, tier3_path_for
from app.shared.engines import PlotEngines
from app.tests.from_s5_world import FromWorld
from utils import table_keys
from utils.recipe_tiers import named_place_index, plot_entry
from utils.step_for_one_plot import with_place_for_one_plot, without_audit_place
from utils.table_keys import clear_data_analysis_recipe_cache

RECIPE_ID = "tiny"
DATA = "sample_id\tgroup\tscore\ns1\tA\t1\ns2\tA\t2\ns3\tB\t3\ns4\tB\t4\ns5\tC\t\ns6\tD\t4\n"
MEAN = {"action": "polars_group_by", "by": ["group"], "named_aggs": {"mean_score": "pl.col('score').mean()"}, "maintain_order": True}


def audit_filter(column, op, value, na="keep", number=1):
    return {"action": "modif_filter", "column": column, "op": op, "value": value, "na": na, "id": f"audit_0a1b2c3d_{number}", "comment": "not of this study"}


class World(FromWorld):
    """`FromWorld` with the named T3 `j3` as the mean score of each group (shared by p_steps and p_steps2) and a group with no score."""

    def __init__(self, root):
        super().__init__(root)
        self.data_file.write_text(DATA)
        self.raw = yaml.safe_load(self.recipe_path.read_text())
        self.raw["data_schemas"]["T"]["tier1"]["steps"] = []
        self.raw["joins"]["J"]["tier2"]["j2"]["steps"] = [{"action": "modif_filter", "column": "score", "op": "ge", "value": 2, "na": "keep"}]
        self.raw["joins"]["J"]["tier3"]["j3"]["steps"] = [MEAN]
        for plot in ("p_steps", "p_steps2"):
            plot_entry(self.raw, plot)["mapping"] = {"x": "group"}
        self.write(self.raw)

    @property
    def recipe_path(self):
        return self.data_analysis_recipes_dir / "tiny.yaml"

    def write(self, raw):
        self.recipe_path.write_text(yaml.safe_dump(raw, sort_keys=False, allow_unicode=True))
        clear_data_analysis_recipe_cache()

    def with_own_steps(self, *steps, raw=None):
        made, plan = with_place_for_one_plot(raw or self.raw, "p_steps")
        assert plan.node == "PS:audit_for_p_steps"
        named_place_index(made)[plan.place_id][2]["steps"].extend(copy.deepcopy(list(steps)))
        self.write(made)
        return made

    def table(self, plot):
        return self.orch.materialize_plot_table(RECIPE_ID, plot, self.anchors).collect()

    def key(self, plot):
        return self.orch.compute_data_analysis_recipe_keys(RECIPE_ID).plot_key_of(plot)

    def direct(self):
        """The shared T3 written directly in Polars, from the file."""
        read = pl.read_csv(self.data_file, separator="\t", schema={"sample_id": pl.String, "group": pl.String, "score": pl.Int64})
        return read.filter((pl.col("score") >= 2) | pl.col("score").is_null()).group_by("group", maintain_order=True).agg(pl.col("score").mean().alias("mean_score"))

    def stored(self):
        return {p.name: (hashlib.sha256(p.read_bytes()).hexdigest(), p.stat().st_mtime_ns) for p in self.anchors.glob("*.parquet")}


OWN, SHARED = "tiny@J__PS_audit_for_p_steps.parquet", "tiny@J__T3_j3.parquet"


@pytest.fixture()
def world(tmp_path):
    clear_data_analysis_recipe_cache()
    yield World(tmp_path)
    clear_data_analysis_recipe_cache()


def test_the_base_numbers_are_the_direct_ones(world):
    assert world.table("p_steps").equals(world.direct()) and world.table("p_steps2").equals(world.direct())
    assert world.direct().to_dict(as_series=False) == {"group": ["A", "B", "C", "D"], "mean_score": [2.0, 3.5, None, 4.0]}


def test_a_removal_after_the_shared_mean_reaches_one_plot_and_does_not_compute_the_mean_again(world):          # MUTATIONS B1, B2, B3
    before, key_before = world.table("p_steps2"), world.key("p_steps2")
    stored_before = world.stored()
    world.with_own_steps(audit_filter("group", "ne", "A"))
    assert world.table("p_steps").equals(world.direct().filter(pl.col("group") != "A"))
    assert world.table("p_steps2").equals(before) and world.key("p_steps2") == key_before != world.key("p_steps")
    after = world.stored()
    assert set(after) - set(stored_before) == {OWN} and all(after[name] == held for name, held in stored_before.items())          # not one stored table of the others was written again


def test_a_mean_that_is_filtered_on_is_the_mean_of_the_shared_t3(world):
    world.with_own_steps(audit_filter("mean_score", "ge", 3.5, na="remove"))
    assert world.table("p_steps").equals(world.direct().filter(pl.col("mean_score") >= 3.5))
    assert world.table("p_steps")["mean_score"].to_list() == [3.5, 4.0]


def test_a_step_that_leaves_no_row_gives_an_empty_table_with_its_columns(world):
    world.with_own_steps(audit_filter("mean_score", "ge", 100, na="remove"))
    empty = world.table("p_steps")
    assert empty.height == 0 and empty.schema == world.direct().schema and world.table("p_steps2").height == 4


@pytest.mark.parametrize("na, groups", [("keep", ["B", "C", "D"]), ("remove", ["B", "D"])])
def test_a_missing_value_after_the_step_is_what_na_says(world, na, groups):
    world.with_own_steps(audit_filter("mean_score", "gt", 2.0, na=na))
    assert world.table("p_steps")["group"].to_list() == groups


def test_a_column_drop_and_a_filter_run_in_their_order(world):
    world.with_own_steps(audit_filter("mean_score", "lt", 4.0), {"action": "polars_drop", "columns": ["mean_score"], "id": "audit_0a1b2c3d_2", "comment": "not shown"})
    assert world.table("p_steps").equals(world.direct().filter((pl.col("mean_score") < 4.0) | pl.col("mean_score").is_null()).drop("mean_score"))
    assert "mean_score" in world.table("p_steps2").columns


def test_a_change_of_the_own_steps_rebuilds_that_plot_only_and_the_same_steps_rebuild_nothing(world):
    world.with_own_steps(audit_filter("group", "ne", "A"))
    for plot in ("p_steps", "p_steps2"):
        world.table(plot)
    first = world.stored()
    for plot in ("p_steps", "p_steps2"):
        world.table(plot)
    assert world.stored() == first                                        # served by key
    world.with_own_steps(audit_filter("group", "ne", "B"))
    assert world.table("p_steps")["group"].to_list() == ["A", "C", "D"]
    world.table("p_steps2")
    assert {name for name, held in world.stored().items() if first.get(name) != held} == {OWN}


def test_a_change_of_the_shared_t3_rebuilds_the_plot_with_its_own_steps_too(world):
    world.with_own_steps(audit_filter("group", "ne", "A"))
    world.table("p_steps")
    first, key = world.stored(), world.key("p_steps")
    other = copy.deepcopy(world.raw)
    other["joins"]["J"]["tier3"]["j3"]["steps"] = [{**MEAN, "named_aggs": {"mean_score": "pl.col('score').max()"}}]
    world.with_own_steps(audit_filter("group", "ne", "A"), raw=other)
    assert world.table("p_steps").to_dict(as_series=False) == {"group": ["B", "C", "D"], "mean_score": [4, None, 4]}
    assert world.key("p_steps") != key
    assert {name for name, held in world.stored().items() if first.get(name) != held} == {OWN, SHARED}


def test_taking_the_place_out_gives_the_recipe_the_table_and_the_key_back_and_leaves_no_file(world):          # MUTATION B4
    before, key = world.table("p_steps"), world.key("p_steps")
    made = world.with_own_steps(audit_filter("group", "ne", "A"))
    world.table("p_steps")
    assert (world.anchors / OWN).exists()
    named_place_index(made)["audit_for_p_steps"][2]["steps"].clear()          # the last step removed
    world.write(made)
    assert world.table("p_steps").equals(before) and not (world.anchors / OWN).exists()
    (world.anchors / OWN).write_bytes(b"left over")
    back = without_audit_place(made, "audit_for_p_steps", original=world.raw)
    assert back == world.raw
    world.write(back)
    assert world.table("p_steps").equals(before) and world.key("p_steps") == key
    world.orch.materialize_tier1(RECIPE_ID, "J", tier1_path_for(world.anchors, RECIPE_ID, "J"))          # the leftovers of a table's places are swept when its Tier 1 is asked for, as for a named T2 or T3
    assert set(world.stored()) == {"tiny@J.parquet", "tiny@J__T2_j2.parquet", SHARED}


def test_a_new_tier1_removes_the_stored_table_of_the_place_at_once(world):          # MUTATION B5
    world.with_own_steps(audit_filter("group", "ne", "A"))
    world.table("p_steps")
    world.data_file.write_text(DATA.replace("s6\tD\t4", "s6\tD\t9"))
    world.orch.materialize_tier1(RECIPE_ID, "J", tier1_path_for(world.anchors, RECIPE_ID, "J"))
    assert OWN not in world.stored()
    assert world.table("p_steps")["mean_score"].to_list() == [3.5, None, 9.0]


def test_the_name_of_the_stored_table_is_its_own(tmp_path):
    raw = {"data_schemas": {"T": {"tier2": {"t2": {"ui_label": "a", "from": "T", "steps": []}},
                                  "tier3": {"t3": {"ui_label": "b", "from": "t2", "steps": []}, "audit_for_p": {"ui_label": "c", "from": "t3", "steps": []}}}}}
    assert named_place_path_for(raw, tmp_path, "r", "audit_for_p") == plot_steps_path_for(tmp_path, "r", "T", "audit_for_p") == tmp_path / "r@T__PS_audit_for_p.parquet"
    assert named_place_path_for(raw, tmp_path, "r", "t3") == tier3_path_for(tmp_path, "r", "T", "t3")
    assert named_place_path_for(raw, tmp_path, "r", "t2") == tier2_path_for(tier1_path_for(tmp_path, "r", "T"), "t2")
    with pytest.raises(KeyError):
        named_place_path_for(raw, tmp_path, "r", "nothing")


def test_a_step_that_cannot_run_names_the_place_and_an_error_of_a_value_names_the_plot(world):          # MUTATION B6
    made = world.with_own_steps(audit_filter("no_such_column", "ne", "A"))
    with pytest.raises(Exception, match=r"T3: steps for this plot \(p_steps\)") as caught:
        world.table("p_steps")
    assert "no_such_column" in str(caught.value) and world.table("p_steps2").height == 4
    said = plot_read_error_text(made, "p_steps", ValueError("bad value"))
    assert "'p_steps' has audit steps of its own" in said and "T3: Score at least 3 without site" in said


def picture(world, plot):
    """The pixels of the plot as HOME draws it (`app.shared.build.draw_plot`)."""
    import matplotlib.pyplot as plt
    figure = draw_plot(PlotEngines(), table_keys.load_data_analysis_recipe(world.recipe_path).raw, plot, world.orch.materialize_plot_table(RECIPE_ID, plot, world.anchors))
    try:
        figure.canvas.draw()
        return bytes(figure.canvas.buffer_rgba())
    finally:
        plt.close(figure)


def test_the_picture_of_the_other_plot_is_unchanged_and_the_plot_with_its_own_steps_is_drawn_from_them(world):          # MUTATION B7
    first = {plot: picture(world, plot) for plot in ("p_steps", "p_steps2")}
    world.with_own_steps(audit_filter("group", "ne", "A"))
    assert picture(world, "p_steps2") == first["p_steps2"] and picture(world, "p_steps") != first["p_steps"]
    world.with_own_steps()          # the empty place is the shared T3 again
    assert picture(world, "p_steps") == first["p_steps"]
