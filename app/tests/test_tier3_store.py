"""The table of a named T3 with steps is stored by its key (D-0343, D-1470, D-1473; FROM-KEYWORD-FORMAT S2).

A named T3 with steps has `<recipe>@<table>__T3_<id>.parquet`, written once with its key (`sparmvet_tier3_key`: the key of the named T2 it reads, then `s3`) and read while the
key matches. A plot holds no steps and stores nothing (D-1426): it reads the place its `from:` names (`materialize_plot_table`).

What is proved, on a staged recipe (table T of 5 rows, joined table C that reads it, named T2 `c2`, named T3 `c3` that reads `c2`, plot `p_steps` that reads `c3`, plot `p_plain`
that reads `c2`):
- the file exists for the named T3, carries its key and the cache version, and holds the rows `materialize_tier3` returns; the named T2 has its own file;
- a second read builds nothing; a change of the named T3's steps rebuilds only its table; a change of the named T2's steps rebuilds the named T2 and the named T3; a changed data
  file rebuilds all;
- a file that is missing, of another key or unreadable is rebuilt, never served; an old table of the label `s3` is not served for a key of label `s2` (D-1472);
- a named T3 that loses its steps (an audit made place left empty) loses its stored table; a named T3 that is not in the recipe any more loses it when T1 is built;
- a table built while its inputs changed is returned and not stored; a recipe handed in stores no named T3;
- the plot reads the table of the place its `from:` names, and a plot of a named place with no table is refused.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_tier3_store.py -q
"""
import json
from pathlib import Path
from unittest import mock

import polars as pl
import pytest

from app.modules.orchestrator import DataOrchestrator
from app.shared.build import TIER3_KEY_META, tier2_path_for, tier3_path_for
from utils.errors import DataAnalysisRecipeError
from utils.table_keys import CACHE_VERSION_META, ENGINE_CACHE_VERSION, clear_data_analysis_recipe_cache

KEEP_FROM_3 = {"action": "modif_filter", "column": "score", "op": "ge", "value": 3, "na": "remove"}
KEEP_UP_TO_4 = {"action": "modif_filter", "column": "score", "op": "le", "value": 4, "na": "remove"}
KEEP_FROM_2 = {"action": "modif_filter", "column": "score", "op": "ge", "value": 2, "na": "remove"}
DROP_GROUP = {"action": "polars_drop", "columns": ["group"]}
DATA = "sample_id\tgroup\tscore\ns1\tA\t1\ns2\tA\t2\ns3\tB\t3\ns4\tB\t4\ns5\tB\t5\n"


class PlaceWorld:
    def __init__(self, root: Path, *, t2=(KEEP_FROM_2,), t3=(KEEP_FROM_3, DROP_GROUP)):
        self.root = root
        self.data_dir = root / "data"
        self.data_analysis_recipes_dir = root / "data_analysis_recipes"
        self.anchors = root / "user" / "anchors"
        for d in (self.data_dir, self.data_analysis_recipes_dir, self.anchors):
            d.mkdir(parents=True, exist_ok=True)
        self.data_file = self.data_dir / "T.tsv"
        self.write_data(DATA)
        self.write(t2=t2, t3=t3)
        self.orch = DataOrchestrator(self.data_analysis_recipes_dir, example_base=root)

    def write_data(self, text: str) -> None:
        self.data_file.write_text(text)

    def write(self, *, t2=(KEEP_FROM_2,), t3=(KEEP_FROM_3, DROP_GROUP)) -> None:
        tier2 = f"    tier2:\n      c2: {{ui_label: C two, from: C, steps: {json.dumps(list(t2))}}}\n" if t2 else ""
        tier3 = f"    tier3:\n      c3: {{ui_label: C three, from: c2, steps: {json.dumps(list(t3))}}}\n" if t2 and t3 else ""
        (self.data_analysis_recipes_dir / "tiny.data.yaml").write_text(f"recipe_id: tiny\ntables:\n  T: {{path: ../data/{self.data_file.name}}}\n")
        (self.data_analysis_recipes_dir / "tiny.yaml").write_text(f"""id: tiny
info: {{ui_label: Tiny}}
data_engine: python-polars
plot_engine: python-plotnine
data_schemas:
  T:
    ui_label: T
    source: {{type: local_tsv}}
    null_values: []
    strip: false
    completion: {{marker: T_not_in_original_data, meaning: no result for this entity}}
    input_fields:
      sample_id: {{original_name: sample_id, type: String, ui_label: Sample, is_entity_id: true}}
      group: {{original_name: group, type: String, ui_label: Group}}
      score: {{original_name: score, type: Int64, ui_label: Score}}
    tier1: {{steps: []}}
joins:
  C:
    ui_label: C
    from: [T]
    tier1: {{steps: []}}
{tier2}{tier3}analysis_groups:
  g:
    ui_label: G
    plots:
      p_steps:
        ui_label: With steps
        from: {"c3" if t2 and t3 else ("c2" if t2 else "C")}
        mapping: {{x: sample_id}}
        layers:
          - name: plotnine_geom_bar
            params: {{}}
      p_plain:
        ui_label: Plain
        from: {"c2" if t2 else "C"}
        mapping: {{x: sample_id}}
        layers:
          - name: plotnine_geom_bar
            params: {{}}
""")
        clear_data_analysis_recipe_cache()

    def keys(self):
        return self.orch.compute_data_analysis_recipe_keys("tiny")

    def t3(self) -> pl.DataFrame:
        return self.orch.materialize_tier3("tiny", "c3", self.anchors, keys=self.keys()).collect()

    def plot(self, plot_id: str) -> pl.DataFrame:
        return self.orch.materialize_plot_table("tiny", plot_id, self.anchors, keys=self.keys()).collect()


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def stored_files(world) -> list:
    return sorted(p.name for p in world.anchors.iterdir() if p.suffix == ".parquet")


def stores_during(action) -> list:
    """The names of the tables written while `action()` runs: a counter of builds."""
    from transformer import anchor
    written: list = []
    real = anchor.write_anchor

    def counting(lf, path, *args, **kwargs):
        written.append(Path(str(path)).name)
        return real(lf, path, *args, **kwargs)

    with mock.patch("app.shared.build.write_anchor", side_effect=counting):
        action()
    return sorted(written)


def test_the_stored_table_has_the_key_of_the_named_t3_and_the_rows_that_are_returned(tmp_path):
    world = PlaceWorld(tmp_path)
    returned = world.t3()
    path = tier3_path_for(world.anchors, "tiny", "C", "c3")
    assert path.exists() and tier2_path_for(world.anchors / "tiny@C.parquet", "c2").exists()
    meta = pl.read_parquet_metadata(str(path))
    assert meta[TIER3_KEY_META] == world.keys().place_key_of("c3")
    assert meta[CACHE_VERSION_META] == ENGINE_CACHE_VERSION and meta["sparmvet_decision_hash"] == meta[TIER3_KEY_META]
    assert pl.read_parquet(path).equals(returned)
    assert ".s2-" in meta[TIER3_KEY_META] and meta[TIER3_KEY_META].count(".s3-") == 1


def test_a_recipe_with_no_named_places_adds_no_file(tmp_path):
    world = PlaceWorld(tmp_path, t2=(), t3=())
    assert world.plot("p_steps").height == 5
    assert stored_files(world) == ["tiny@C.parquet"], "T3 = T2 = T1: one file"


def test_a_second_read_builds_nothing_and_gives_the_same_rows(tmp_path):
    world = PlaceWorld(tmp_path)
    first = world.t3()
    again: list = []
    assert stores_during(lambda: again.append(world.t3())) == [] and again[0].equals(first)


def test_a_change_of_the_named_t3_steps_rebuilds_only_its_table(tmp_path):
    world = PlaceWorld(tmp_path, t3=[KEEP_FROM_3])
    world.t3()
    world.write(t2=[KEEP_FROM_2], t3=[KEEP_UP_TO_4])
    rows: list = []
    assert stores_during(lambda: rows.append(world.t3())) == ["tiny@C__T3_c3.parquet"], "Tier 1 and the named T2 are served"
    assert sorted(rows[0]["sample_id"].to_list()) == ["s2", "s3", "s4"]


def test_a_change_of_the_named_t2_steps_rebuilds_the_named_t2_and_the_named_t3_and_not_tier1(tmp_path):
    world = PlaceWorld(tmp_path, t3=[DROP_GROUP])
    world.t3()
    world.write(t2=[KEEP_FROM_3], t3=[DROP_GROUP])
    assert stores_during(world.t3) == ["tiny@C__T2_c2.parquet", "tiny@C__T3_c3.parquet"]


def test_a_changed_data_file_rebuilds_the_three_tables(tmp_path):
    world = PlaceWorld(tmp_path)
    world.t3()
    world.write_data("sample_id\tgroup\tscore\ns1\tA\t1\ns2\tA\t2\ns3\tB\t3\ns4\tB\t4\ns5\tB\t6\ns6\tB\t7\n")
    clear_data_analysis_recipe_cache()
    rows: list = []
    assert stores_during(lambda: rows.append(world.t3())) == ["tiny@C.parquet", "tiny@C__T2_c2.parquet", "tiny@C__T3_c3.parquet"]
    assert "s6" in rows[0]["sample_id"].to_list()


@pytest.mark.parametrize("damage", ["missing", "another key", "corrupt", "old label s3 key"])
def test_a_missing_or_wrong_or_unreadable_file_is_rebuilt_never_served(tmp_path, damage):
    world = PlaceWorld(tmp_path)
    good = world.t3()
    path = tier3_path_for(world.anchors, "tiny", "C", "c3")
    if damage == "missing":
        path.unlink()
    elif damage == "corrupt":
        path.write_bytes(b"this is not a parquet file")
    else:
        # D-1472: the steps of a named T2 were once the tier 3 of a plot, with the label s3; that table is not served for the key of label s2
        key = "not-this-key" if damage == "another key" else world.keys().place_key_of("c2").replace(".s2-", ".s3-")
        pl.DataFrame({"sample_id": ["zzz"], "score": [9]}).write_parquet(path, metadata={TIER3_KEY_META: key, "sparmvet_decision_hash": key})
    rows: list = []
    assert stores_during(lambda: rows.append(world.t3())) == ["tiny@C__T3_c3.parquet"] and rows[0].equals(good)
    assert pl.read_parquet_metadata(str(path))[TIER3_KEY_META] == world.keys().place_key_of("c3")


def test_an_old_label_s3_table_at_the_place_of_a_named_t2_is_not_served(tmp_path):
    world = PlaceWorld(tmp_path, t3=())
    good = world.plot("p_plain")
    t2_path = tier2_path_for(world.anchors / "tiny@C.parquet", "c2")
    key = world.keys().place_key_of("c2")
    old = key.replace(".s2-", ".s3-")
    pl.DataFrame({"sample_id": ["zzz"], "score": [9]}).write_parquet(t2_path, metadata={"sparmvet_tier2_key": old, "sparmvet_decision_hash": old})
    assert world.plot("p_plain").equals(good)


def test_a_named_t3_that_loses_its_steps_loses_its_stored_table(tmp_path):
    world = PlaceWorld(tmp_path)
    world.t3()
    assert "tiny@C__T3_c3.parquet" in stored_files(world)
    raw_path = world.data_analysis_recipes_dir / "tiny.yaml"
    text = raw_path.read_text().replace(json_steps := json.dumps([KEEP_FROM_3, DROP_GROUP]), "[]")
    assert json_steps not in text
    raw_path.write_text(text)
    clear_data_analysis_recipe_cache()
    assert world.t3().height == 4, "it reads its named T2 now"
    assert "tiny@C__T3_c3.parquet" not in stored_files(world)


def test_a_named_t3_that_is_not_in_the_recipe_any_more_loses_its_table_when_tier1_is_built(tmp_path):
    world = PlaceWorld(tmp_path)
    world.t3()
    world.write(t2=[KEEP_FROM_2], t3=())
    keys = world.keys()
    world.orch.materialize_tier1("tiny", "C", world.anchors / "tiny@C.parquet", keys=keys)
    assert "tiny@C__T3_c3.parquet" not in stored_files(world)


def test_a_table_built_while_its_inputs_changed_is_returned_and_not_stored(tmp_path):
    world = PlaceWorld(tmp_path)
    told: list = []
    import app.modules.orchestrator as orchestrator_module
    real = orchestrator_module.dataset_file_hashes
    calls = {"n": 0}

    def hashes_that_see_a_change(files):
        calls["n"] += 1
        found = real(files)
        if calls["n"] > 1:
            world.write_data("sample_id\tgroup\tscore\ns1\tA\t1\n")
        return found

    keys = world.keys()
    with mock.patch.object(orchestrator_module, "dataset_file_hashes", side_effect=hashes_that_see_a_change):
        table = world.orch.materialize_tier3("tiny", "c3", world.anchors, keys=keys, on_inputs_changed=told.append)
    assert table.collect().height > 0
    assert not tier3_path_for(world.anchors, "tiny", "C", "c3").exists(), "a table that mixes two states of its inputs is not stored"
    assert told, "the caller is told"


def test_a_recipe_handed_in_stores_no_named_t3_table(tmp_path):
    from utils.table_keys import load_data_analysis_recipe, loaded_from_resolved
    world = PlaceWorld(tmp_path)
    original = load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml")
    handed = loaded_from_resolved(original, original.raw)
    keys = world.orch.compute_data_analysis_recipe_keys("tiny", loaded=handed)
    rows = world.orch.materialize_tier3("tiny", "c3", world.anchors, keys=keys, loaded=handed).collect()
    assert rows.height > 0
    assert not any("T3" in name for name in stored_files(world)), "the audit copy keeps its own folder protocol"


def test_a_plot_reads_the_table_of_the_place_its_from_names(tmp_path):
    world = PlaceWorld(tmp_path)
    assert world.plot("p_steps").equals(world.t3()) and "group" not in world.plot("p_steps").columns
    assert world.plot("p_plain").height == 4 and "group" in world.plot("p_plain").columns


def test_materialize_tier3_refuses_a_name_that_is_not_a_named_t3(tmp_path):
    world = PlaceWorld(tmp_path)
    with pytest.raises(DataAnalysisRecipeError, match="no named T3 'c2'"):
        world.orch.materialize_tier3("tiny", "c2", world.anchors, keys=world.keys())
    with pytest.raises(DataAnalysisRecipeError):
        world.orch.materialize_plot_table("tiny", "no_such_plot", world.anchors, keys=world.keys())
