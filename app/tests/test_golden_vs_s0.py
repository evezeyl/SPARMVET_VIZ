"""The gate of the `from:` rewrite: the tables of every recipe equal S0, the Gallery equals S0, the pictures equal S0b (slice S4).

The records of the form before `from:` are frozen in `app/tests/golden/s0_old_form/`; `assets/scripts/golden_vs_s0.py` builds the same records from the
recipes as they are now and compares them by the reviewed mapping. This test runs that comparison on the tables and the Gallery (the plot and component
pictures are drawn by `test_golden_s0b_pictures.py`, compared with its own file, and its file is compared here with the frozen S0b one by name). A recipe whose data
changed is not compared any more (item 529; `golden_vs_s0.LEFT_OUT`); every other one is. It proves
that the comparison can fail: a dropped plot, a dropped table, a changed step and a changed picture are each a difference.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_golden_vs_s0.py -q
"""
import copy
import importlib.util
import json
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[2]
OLD = ROOT / "app" / "tests" / "golden" / "s0_old_form"
GOLDEN = ROOT / "app" / "tests" / "golden"


def _load(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "assets" / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gate = _load("golden_vs_s0")


def _json(path):
    return json.loads(path.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def old():
    return {n: _json(OLD / f"{n}.json") for n in ("baseline", "from_s0_golden", "from_s0b_pictures")}


@pytest.fixture(scope="module")
def mapping():
    return yaml.safe_load((ROOT / gate.MAPPING).read_text(encoding="utf-8"))["recipes"]


@pytest.fixture(scope="module")
def found():
    return gate.build_now(gate._gb(), False)


def test_every_table_and_the_gallery_equal_s0(old, mapping, found):
    assert gate.compare_sets(old["baseline"], old["from_s0_golden"], found["baseline"], found["s0"], mapping) == []


def test_the_recipes_left_out_are_exactly_these():
    """A recipe that is left out is not compared with the old values any more, so no name comes in by itself."""
    copies = "app/tests/equality/recipes 1_test_data_ST22_dummy_"
    assert set(gate.LEFT_OUT) == {"testing/recipes cgmlst_hamming", "testing/recipes 1_test_data_ST22_dummy", "testing/recipes 3_test_no_joins",
                                  "testing/recipes figshare_integration", copies + "dirty", copies + "dirty_no_null_text", copies + "emptied"}, (
        "LEFT_OUT of assets/scripts/golden_vs_s0.py changed. A name may be added only when the data of that recipe changed on purpose, by a decision "
        "(item 529), or when its tables were decided anew; write which data file or item beside it, then change this list.")


def test_the_counts_of_the_named_places(found):
    from utils.recipe_tiers import named_place_index
    import yaml as _y

    def count(folder, names):
        t2 = t3 = 0
        for name in names:
            raw = _y.safe_load((ROOT / folder / f"{name}.yaml").read_text(encoding="utf-8"))
            for tier, _, _ in named_place_index(raw).values():
                t2 += tier == "tier2"
                t3 += tier == "tier3"
        return t2, t3
    # all named places (D-1450, D-1469; design 11.1): shipped recipes 16 and 11 (the includes are read by the loader, so the files are loaded below)
    from utils.config_loader import ConfigManager
    total = [0, 0]
    for rid in ("1_test_data_ST22_dummy", "cgmlst_hamming", "figshare_integration", "3_test_no_joins", "stress_test_master"):
        raw = ConfigManager(str(ROOT / "testing" / "recipes" / f"{rid}.yaml")).raw_config
        for tier, _, _ in named_place_index(raw).values():
            total[0] += tier == "tier2"
            total[1] += tier == "tier3"
    raw = ConfigManager(str(ROOT / "testing" / "recipes" / "retest" / "retest_tier2.yaml")).raw_config
    total[0] += sum(1 for t, _, _ in named_place_index(raw).values() if t == "tier2")
    assert total == [18, 11]     # demo: 12 T2 and 8 T3; cgmlst: 2 and 3; figshare: 3; retest_tier2: 1
    eq = [0, 0]
    for rid in ("1_test_data_ST22_dummy_dirty", "1_test_data_ST22_dummy_dirty_no_null_text", "1_test_data_ST22_dummy_emptied"):
        raw = ConfigManager(str(ROOT / "app" / "tests" / "equality" / "recipes" / f"{rid}.yaml")).raw_config
        for tier, _, _ in named_place_index(raw).values():
            eq[0] += tier == "tier2"
            eq[1] += tier == "tier3"
    # per recipe 4 named T2 (hits_by_gene_count, disinfectant_hits, one_row_per_sample, plasmid_counts) and 5 named T3 (hits_no_hit_labelled, disinfectant_genes_per_sample,
    # plasmid_share_by_country, predicted_mdr_per_country, predicted_mdr_per_source);
    # every one is compared with its hand-written counterpart (app/tests/equality/reference_1_test_data_ST22_dummy.py PLACES, test_recipe_equals_hand_written.py)
    assert eq == [12, 15]


def test_the_s0b_file_now_is_the_frozen_one_with_the_new_names(old):
    from viz_factory.old_names import old_component_names
    assert gate.compare_pictures(old["from_s0b_pictures"], _json(GOLDEN / "from_s0b_pictures.json"), old_component_names()) == []


# -- the gate can fail --------------------------------------------------------------------------

def test_a_removed_component_is_left_out_only_when_its_record_is_a_refusal():
    def compare(record):
        return gate.compare_pictures({"sets": {}, "components": {"guide_label": record}}, {"sets": {}, "components": {}}, {})
    assert compare({"error": "guide_label cannot work"}) == []
    assert compare({"sha256": "abc"}) == ["component guide_label: not recorded under guide_label"]

def test_a_dropped_plot_a_dropped_table_and_a_dropped_recipe_are_differences(old, mapping, found):
    broken = copy.deepcopy(found)
    rec = broken["baseline"]["recipes"]["stress_test_master"]
    del rec["plots"]["stress_species_amr"]
    del rec["reads"]["stress_species_amr"]
    del rec["t1"]["Master_Collection"]
    del broken["s0"]["sets"]["testing/recipes/retest"]["recipes"]["retest_tier2"]
    text = "\n".join(gate.compare_sets(old["baseline"], old["from_s0_golden"], broken["baseline"], broken["s0"], mapping))
    assert "plot stress_species_amr" in text and "table read by stress_species_amr" in text and "T1 of Master_Collection" in text
    assert "retest_tier2: recipe of S0 not built" in text


def _recorded(old):
    """{"<set> <recipe id>": (set, recipe id)} of every recipe that S0 recorded."""
    sets = {"testing/recipes": old["baseline"]["recipes"], **{name: body["recipes"] for name, body in old["from_s0_golden"]["sets"].items()}}
    return {f"{name} {rid}": (name, rid) for name, recipes in sets.items() for rid in recipes}


def test_every_recipe_that_is_not_left_out_by_name_is_still_compared(old, mapping, found):
    recorded = _recorded(old)
    assert set(gate.LEFT_OUT) <= set(recorded), "a name in LEFT_OUT that S0 does not hold leaves nothing out"
    assert all(why.strip() for why in gate.LEFT_OUT.values())
    for label, (set_name, rid) in recorded.items():
        broken = copy.deepcopy(found)
        recipes = broken["baseline"]["recipes"] if set_name == "testing/recipes" else broken["s0"]["sets"][set_name]["recipes"]
        del recipes[rid]
        lines = gate.compare_sets(old["baseline"], old["from_s0_golden"], broken["baseline"], broken["s0"], mapping)
        assert lines == ([] if label in gate.LEFT_OUT else [f"{label}: recipe of S0 not built now"]), label


def test_every_picture_set_recipe_that_is_not_left_out_is_still_compared(old):
    for set_name, body in old["from_s0b_pictures"]["sets"].items():
        for rid in body["recipes"]:
            broken = copy.deepcopy(old["from_s0b_pictures"])
            del broken["sets"][set_name]["recipes"][rid]
            lines = gate.compare_pictures(old["from_s0b_pictures"], broken, {})
            assert bool(lines) == (f"{set_name} {rid}" not in gate.LEFT_OUT), (set_name, rid)


def test_a_changed_table_and_a_changed_place_are_differences(old, mapping, found):
    broken = copy.deepcopy(found)
    broken["baseline"]["recipes"]["stress_test_master"]["reads"]["stress_species_amr"]["sha256"] = "0" * 64
    lines = gate.compare_sets(old["baseline"], old["from_s0_golden"], broken["baseline"], broken["s0"], mapping)
    assert any("table read by stress_species_amr" in line for line in lines)
    moved = copy.deepcopy(found)
    moved["baseline"]["recipes"]["stress_test_master"]["reads"]["stress_species_amr"]["place"] = "T2"
    lines = gate.compare_sets(old["baseline"], old["from_s0_golden"], moved["baseline"], moved["s0"], mapping)
    assert any("place of stress_species_amr" in line for line in lines)


def test_the_new_words_of_a_failed_table_excuse_only_the_words(old, mapping, found):
    """D-1766 changed how a place is named in the failure of the retest recipe whose step selects a column that is not there. The table did not build at S0 and does not build now:
    another reason, a table that builds, or the same words in another table is still a difference."""
    where = ("s0", "sets", "testing/recipes/retest", "recipes", "retest_bad_select_column", "t1")

    def lines_with(value):
        broken = copy.deepcopy(found)
        held = broken
        for key in where:
            held = held[key]
        assert held["Genes_joined"]["error"].startswith("TransformationError: T1: Genes (table) cannot be built: ")
        held["Genes_joined"] = value(held["Genes_joined"])
        return gate.compare_sets(old["baseline"], old["from_s0_golden"], broken["baseline"], broken["s0"], mapping)

    told = "testing/recipes/retest retest_bad_select_column: T1 of Genes_joined differs or is not there"
    assert lines_with(lambda rec: rec) == []
    assert lines_with(lambda rec: {"error": rec["error"].replace('"phenotype"', '"genotype"')}) == [told]
    assert lines_with(lambda rec: {"rows": 3, "columns": ["sample_id:String"], "sha256": "0" * 64}) == [told]
    assert not gate.same_failure({"error": "TransformationError: x"}, {"error": "TransformationError: y"}, None)


def test_a_changed_gallery_picture_and_a_dropped_example_are_differences(old, mapping, found):
    broken = copy.deepcopy(found)
    names = sorted(broken["s0"]["gallery"])
    broken["s0"]["gallery"][names[0]]["picture"]["pixels_sha256"] = "0" * 64
    del broken["s0"]["gallery"][names[1]]
    lines = gate.compare_sets(old["baseline"], old["from_s0_golden"], broken["baseline"], broken["s0"], mapping)
    assert any(names[0] in line and "picture" in line for line in lines) and any(names[1] in line for line in lines)


def test_a_dropped_step_of_a_migrated_place_is_seen_in_the_values(old, mapping, monkeypatch):
    """Break the table a plot reads on purpose (it gives one row only): the gate sees it."""
    from app.modules.orchestrator import DataOrchestrator
    gb = gate._gb()
    original = DataOrchestrator.materialize_plot_table

    def without_rows(self, *args, **kwargs):
        return original(self, *args, **kwargs).head(1)

    monkeypatch.setattr(DataOrchestrator, "materialize_plot_table", without_rows)
    monkeypatch.chdir(ROOT)
    record = gb.build_recipe("stress_test_master", Path("testing/recipes"), True, True)
    lines = gate.compare_recipe("testing/recipes", "stress_test_master", old["baseline"]["recipes"]["stress_test_master"], record, mapping)
    assert any("table read by" in line for line in lines)


def test_a_changed_plot_picture_and_a_dropped_plot_picture_are_differences(old):
    now = copy.deepcopy(old["from_s0b_pictures"])
    now["sets"]["testing/recipes"]["recipes"]["stress_test_master"]["pictures"]["stress_species_amr"]["rgba_sha256"] = "0" * 64
    del now["sets"]["testing/recipes/retest"]["recipes"]["retest_tier2"]["pictures"]["value_by_group"]
    lines = gate.compare_pictures(old["from_s0b_pictures"], now, {})
    assert any("plot stress_species_amr" in line for line in lines) and any("plot value_by_group" in line for line in lines) and len(lines) == 2
