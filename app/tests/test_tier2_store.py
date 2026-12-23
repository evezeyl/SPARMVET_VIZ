"""Tier 2 is stored as a parquet with a chained key (ADR-089 point 6, fork issue evezeyl/SPARMVET_VIZ#10).

Same tiny data analysis recipe as test_cache_chain.py. Rewrite detection: after the first build both parquet
files get an old modification time; a rewrite shows as a different one.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_tier2_store.py -q
"""
import os

import pytest

from utils.table_keys import clear_data_analysis_recipe_cache
from app.shared.build import TIER2_KEY_META, tier2_path_for
from app.tests.test_cache_chain import FILTER_A, FILTER_B, OLD_MTIME_NS, World
from utils.hashing import get_parquet_metadata_hash


PLACE = "C_t2"          # the named T2 that the World writes when it has tier 2 steps


class Tier2World(World):
    def __init__(self, root):
        super().__init__(root)
        self.t2 = tier2_path_for(self.anchor, PLACE)

    def read_t2(self):
        """One session reads T2: keys first, then the stored file. Returns the rows."""
        keys = self.orch.compute_data_analysis_recipe_keys("tiny")
        lf = self.orch.materialize_tier2("tiny", PLACE, self.anchor, keys=keys)
        return sorted(lf.collect().to_dicts(), key=lambda r: r["sample_id"])

    def pin_both(self):
        for p in (self.anchor, self.t2):
            if p.exists():
                os.utime(p, ns=(OLD_MTIME_NS, OLD_MTIME_NS))

    @staticmethod
    def rewritten(path):
        return os.stat(path).st_mtime_ns != OLD_MTIME_NS


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


@pytest.fixture
def world(tmp_path):
    """A data analysis recipe whose join has one tier2 step (keep group A), already built once."""
    w = Tier2World(tmp_path)
    w.write_data_analysis_recipe(steps_tier2=[FILTER_A])
    rows = w.read_t2()
    assert [r["sample_id"] for r in rows] == ["s1", "s2"]
    w.pin_both()
    return w


def test_tier2_is_written_next_to_tier1_with_its_chained_key(world):
    keys = world.orch.compute_data_analysis_recipe_keys("tiny")
    assert world.t2.name == f"{world.anchor.stem}__T2_C_t2.parquet" and world.t2.parent == world.anchor.parent
    assert get_parquet_metadata_hash(str(world.t2), TIER2_KEY_META) == keys.place_key_of(PLACE)


def test_nothing_changed_reads_the_stored_file(world):
    rows = world.read_t2()
    assert [r["sample_id"] for r in rows] == ["s1", "s2"]
    assert not world.rewritten(world.t2) and not world.rewritten(world.anchor)


def test_tier2_step_change_recomputes_only_tier2(world):
    world.write_data_analysis_recipe(steps_tier2=[FILTER_B])
    rows = world.read_t2()
    assert [r["sample_id"] for r in rows] == ["s3"]
    assert world.rewritten(world.t2)
    assert not world.rewritten(world.anchor), "a Tier 2 step must not rewrite the Tier 1 file"


def test_tier1_change_recomputes_both(world):
    world.write_data("sample_id\tgroup\ns1\tA\ns2\tA\ns3\tB\ns4\tA\n")
    rows = world.read_t2()
    assert [r["sample_id"] for r in rows] == ["s1", "s2", "s4"]
    assert world.rewritten(world.anchor) and world.rewritten(world.t2)


def test_missing_tier2_file_is_recomputed_from_tier1(world):
    world.t2.unlink()
    rows = world.read_t2()
    assert [r["sample_id"] for r in rows] == ["s1", "s2"]
    assert world.t2.exists() and not world.rewritten(world.anchor)


def _build_t1(w) -> int:
    keys = w.orch.compute_data_analysis_recipe_keys("tiny")
    return len(w.orch.materialize_tier1("tiny", "C", w.anchor, keys=keys).collect())


def test_a_table_with_no_named_t2_stores_no_tier2_file_and_its_plot_reads_tier1(tmp_path):
    w = Tier2World(tmp_path)
    w.write_data_analysis_recipe(steps_tier2=[])
    assert _build_t1(w) == 3
    assert not w.t2.exists() and not list(w.anchor.parent.glob("*__T2_*"))
    keys = w.orch.compute_data_analysis_recipe_keys("tiny")
    assert keys.plot_key_of("p") == keys.tier1_key_of("C")


def test_the_file_of_a_removed_named_t2_is_removed_when_the_table_is_built(world):
    """A leftover that cannot be served today can be served by a later bug (section 9): the file of a place the recipe no longer has goes."""
    assert world.t2.exists()
    world.write_data_analysis_recipe(steps_tier2=[])
    assert _build_t1(world) == 3
    assert not world.t2.exists()


def test_the_file_of_a_renamed_named_t2_is_removed_and_the_file_of_a_table_that_looks_like_one_is_kept(tmp_path):
    from app.modules.orchestrator import DataOrchestrator
    from app.shared.build import tier1_path_for, tier3_path_for
    t1 = tier1_path_for(tmp_path, "r", "C")
    raw = {"data_schemas": {"C": {"tier2": {"now": {"ui_label": "N", "from": "C", "steps": [{"action": "polars_head", "n": 1}]}}}, "C__T2_x": {}}, "analysis_groups": {}}
    stale_t2 = tier2_path_for(t1, "old_name")
    stale_t3 = tier3_path_for(tmp_path, "r", "C", "old_t3")
    kept_place = tier2_path_for(t1, "now")
    other_table = tier1_path_for(tmp_path, "r", "C__T2_x")                  # `r@C__T2_x.parquet` is the table `C__T2_x`, not a place of `C`
    other_recipe = tier2_path_for(tier1_path_for(tmp_path, "s", "C"), "old_name")
    for f in (stale_t2, stale_t3, kept_place, other_table, other_recipe):
        f.write_bytes(b"x")
    DataOrchestrator._remove_orphan_place_files(raw, "r", "C", t1)
    assert not stale_t2.exists() and not stale_t3.exists()
    assert kept_place.exists() and other_table.exists() and other_recipe.exists()


# -- cleanup: no false T2 stays on disk (edge cases) ------------------------------------------

def test_moving_the_tier2_steps_to_tier1_removes_the_tier2_file_without_reading_t2(world):
    """Only Tier 1 is read afterwards: the old T2 must still go, it would be a false T2."""
    world.write_data_analysis_recipe(steps_tier1=[FILTER_A], steps_tier2=[])
    keys = world.orch.compute_data_analysis_recipe_keys("tiny")
    rows = world.orch.materialize_tier1("tiny", "C", world.anchor, keys=keys).collect().to_dicts()
    assert sorted(r["sample_id"] for r in rows) == ["s1", "s2"]
    assert not world.t2.exists()


def test_a_rebuilt_tier1_removes_the_old_tier2_even_when_tier2_is_not_read(world):
    world.write_data("sample_id\tgroup\ns1\tA\ns2\tA\ns3\tB\ns4\tA\n")
    keys = world.orch.compute_data_analysis_recipe_keys("tiny")
    world.orch.materialize_tier1("tiny", "C", world.anchor, keys=keys)
    assert not world.t2.exists()


def test_a_valid_tier1_with_tier2_steps_keeps_the_tier2_file(world):
    keys = world.orch.compute_data_analysis_recipe_keys("tiny")
    world.orch.materialize_tier1("tiny", "C", world.anchor, keys=keys)
    assert world.t2.exists() and not world.rewritten(world.t2)


def test_a_corrupt_tier2_file_is_recomputed(world):
    world.t2.write_bytes(b"not a parquet file")
    rows = world.read_t2()
    assert [r["sample_id"] for r in rows] == ["s1", "s2"]


def test_a_tier2_step_that_removes_every_row_gives_an_empty_but_valid_tier2(world):
    world.write_data_analysis_recipe(steps_tier2=[{"action": "modif_filter", "column": "group", "op": "eq", "value": "Z", "na": "remove"}])
    assert world.read_t2() == []
    world.pin_both()
    assert world.read_t2() == []
    assert not world.rewritten(world.t2)


# -- the stored file must be readable again (found by the real export download test) ----------

def test_the_stored_tier2_with_categorical_columns_and_nulls_reads_back(tmp_path):
    """Categorical columns (the data analysis recipe default for ids and categories) with missing values.

    The first read computes and writes the file; the second reads it back. A writer whose output
    Polars cannot decode would fail here, and HOME would silently fall back to Tier 1.
    """
    w = Tier2World(tmp_path)
    w.write_data("sample_id\tgroup\ns1\tA\ns2\t\ns3\tA\ns4\tB\n")
    w.write_data_analysis_recipe(steps_tier2=[{"action": "polars_unique", "subset": ["sample_id"], "keep": "first", "maintain_order": True}])
    first = w.read_t2()
    assert [r["sample_id"] for r in first] == ["s1", "s2", "s3", "s4"]
    assert first[1]["group"] is None
    w.pin_both()
    second = w.read_t2()                                   # read back from the stored file
    assert second == first and not w.rewritten(w.t2)
    import polars as pl
    assert pl.read_parquet(w.t2).height == 4               # and readable outside the orchestrator


# -- a join reads the tier 1 of its ingredient, never the named T2 of it (D-1365; lost with test_schema_tier2.py) ----------------------------------------------------

def test_a_join_reads_the_tier_1_of_a_table_that_has_a_named_t2_and_the_named_t2_is_a_result_of_its_own(tmp_path):
    """The table T has a named T2 that keeps group A; the join J reads T. J holds every row of T's tier 1, the named T2 holds the two rows of group A.
    MUTATION J1: the join reads the named T2 of its ingredient (J loses the rows of group B)."""
    import yaml
    from app.tests.from_s5_world import FromWorld
    world = FromWorld(tmp_path)
    path = world.data_analysis_recipes_dir / "tiny.yaml"
    recipe = yaml.safe_load(path.read_text())
    recipe["data_schemas"]["T"]["tier2"] = {"t_a": {"ui_label": "Group A", "from": "T", "steps": [FILTER_A]}}
    path.write_text(yaml.safe_dump(recipe))
    clear_data_analysis_recipe_cache()
    keys = world.orch.compute_data_analysis_recipe_keys("tiny")
    joined = world.orch.materialize_tier1("tiny", "J", world.anchors / "tiny@J.parquet", keys=keys).collect()
    assert sorted(joined["sample_id"].to_list()) == ["s1", "s2", "s3", "s4"], "T's tier 1 (score at most 4), whatever T's named T2 keeps"
    own = world.orch.materialize_tier2("tiny", "t_a", world.anchors / "tiny@T.parquet", keys=keys).collect()
    assert sorted(own["sample_id"].to_list()) == ["s1", "s2"], "the named T2 of T is T's result, built from T's tier 1"
