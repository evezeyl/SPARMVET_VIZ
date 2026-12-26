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
    lines, placed = gate.compare_sets(old["baseline"], old["from_s0_golden"], found["baseline"], found["s0"], mapping)
    assert lines == []
    assert len(placed) == 4, placed        # plasmid_by_country: the shipped recipe and the three equality copies (257.1, D-1469)


def test_the_two_multi_resistance_plots_keep_their_values_after_the_move_of_d1469(old, found):
    now = found["baseline"]["recipes"]["1_test_data_ST22_dummy"]["reads"]
    was = old["baseline"]["recipes"]["1_test_data_ST22_dummy"]["reads"]
    for plot in ("multi_resistance_by_country", "multi_resistance_by_source"):
        assert now[plot]["sha256"] == was[plot]["sha256"] and now[plot]["place"] == "T3 own"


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
    # all named places (D-1450, D-1469; design 11.1): shipped recipes 14 and 7 (the includes are read by the loader, so the files are loaded below)
    from utils.config_loader import ConfigManager
    total = [0, 0]
    for rid in ("1_test_data_ST22_dummy", "cgmlst_hamming", "figshare_integration", "3_test_no_joins", "stress_test_master"):
        raw = ConfigManager(str(ROOT / "testing" / "recipes" / f"{rid}.yaml")).raw_config
        for tier, _, _ in named_place_index(raw).values():
            total[0] += tier == "tier2"
            total[1] += tier == "tier3"
    raw = ConfigManager(str(ROOT / "testing" / "recipes" / "retest" / "retest_tier2.yaml")).raw_config
    total[0] += sum(1 for t, _, _ in named_place_index(raw).values() if t == "tier2")
    assert total == [14, 7]
    eq = [0, 0]
    for rid in ("1_test_data_ST22_dummy_dirty", "1_test_data_ST22_dummy_dirty_no_null_text", "1_test_data_ST22_dummy_emptied"):
        raw = ConfigManager(str(ROOT / "app" / "tests" / "equality" / "recipes" / f"{rid}.yaml")).raw_config
        for tier, _, _ in named_place_index(raw).values():
            eq[0] += tier == "tier2"
            eq[1] += tier == "tier3"
    # per recipe 3 named T2 (hits_by_gene_count, one_row_per_sample, plasmid_counts) and 3 named T3 (hits_no_hit_labelled, multiresistant_per_country, multiresistant_per_source);
    # every one is compared with its hand-written counterpart (app/tests/equality/reference_1_test_data_ST22_dummy.py PLACES, test_recipe_equals_hand_written.py)
    assert eq == [9, 9]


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
    rec = broken["baseline"]["recipes"]["1_test_data_ST22_dummy"]
    del rec["plots"]["mlst_bar"]
    del rec["reads"]["year_distribution"]
    del rec["t1"]["ResFinder"]
    del broken["baseline"]["recipes"]["figshare_integration"]
    lines, _ = gate.compare_sets(old["baseline"], old["from_s0_golden"], broken["baseline"], broken["s0"], mapping)
    text = "\n".join(lines)
    assert "plot mlst_bar" in text and "year_distribution" in text and "T1 of ResFinder" in text and "figshare_integration: recipe of S0 not built" in text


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
        lines, _ = gate.compare_sets(old["baseline"], old["from_s0_golden"], broken["baseline"], broken["s0"], mapping)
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
    broken["baseline"]["recipes"]["1_test_data_ST22_dummy"]["reads"]["multi_resistance_by_country"]["sha256"] = "0" * 64
    broken["baseline"]["recipes"]["1_test_data_ST22_dummy"]["reads"]["mlst_bar"]["place"] = "T1"
    lines, _ = gate.compare_sets(old["baseline"], old["from_s0_golden"], broken["baseline"], broken["s0"], mapping)
    assert any("multi_resistance_by_country" in line for line in lines) and any("place of mlst_bar" in line for line in lines)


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
        return gate.compare_sets(old["baseline"], old["from_s0_golden"], broken["baseline"], broken["s0"], mapping)[0]

    told = "testing/recipes/retest retest_bad_select_column: T1 of Genes_joined differs or is not there"
    assert lines_with(lambda rec: rec) == []
    assert lines_with(lambda rec: {"error": rec["error"].replace('"phenotype"', '"genotype"')}) == [told]
    assert lines_with(lambda rec: {"rows": 3, "columns": ["sample_id:String"], "sha256": "0" * 64}) == [told]
    assert not gate.same_failure({"error": "TransformationError: x"}, {"error": "TransformationError: y"}, None)


def test_an_added_column_excuses_only_itself_in_the_recipes_named_for_it(old, mapping, found):
    """`accession` was added to the demo tables after S0 (D-0111). A value that changes beside it, and the same column in a recipe not named, are still differences."""
    label = "testing/recipes 1_test_data_ST22_dummy"
    rec = found["baseline"]["recipes"]["1_test_data_ST22_dummy"]["t1"]["ResFinder"]
    was = old["baseline"]["recipes"]["1_test_data_ST22_dummy"]["t1"]["ResFinder"]
    assert not gate.same_table(was, rec) and gate.same_table(was, gate.as_of_s0(was, rec, label)), "the only difference is the column"
    assert not gate.same_table(was, gate.as_of_s0(was, rec, "testing/recipes cgmlst_hamming"))
    changed = {**rec, gate.WITHOUT_ADDED: {**rec[gate.WITHOUT_ADDED], "sha256": "0" * 64}}
    assert not gate.same_table(was, gate.as_of_s0(was, changed, label))


def test_the_nan_hits_excuse_only_the_named_tables_and_plots_of_the_dirty_recipes(old, mapping, found):
    """D-0113: the dirty recipes differ from S0 where they held a NaN hit. Another table of the same recipe, a dropped named table and a changed place are still differences."""
    name = "1_test_data_ST22_dummy_dirty"
    broken = copy.deepcopy(found)
    rec = broken["s0"]["sets"]["app/tests/equality/recipes"]["recipes"][name]
    del rec["t1"]["ResFinder_with_metadata"]
    rec["reads"]["multi_resistance_by_country"]["sha256"] = "0" * 64
    rec["reads"]["plasmid_by_country"]["place"] = "T1"
    lines, _ = gate.compare_sets(old["baseline"], old["from_s0_golden"], broken["baseline"], broken["s0"], mapping)
    text = "\n".join(line for line in lines if name in line)
    assert "T1 of ResFinder_with_metadata " in text and "table read by multi_resistance_by_country" in text and "place of plasmid_by_country" in text
    for where, key, value in (("t1", "rows", 60), ("t1", "columns", []), ("reads", "rows", 30)):      # the excused table and plot, changed another way
        broken = copy.deepcopy(found)
        rec = broken["s0"]["sets"]["app/tests/equality/recipes"]["recipes"][name]
        item = "ResFinder_with_metadata" if where == "t1" else "plasmid_by_country"
        rec[where][item][key] = value
        rec[where][item].pop(gate.WITHOUT_ADDED, None)
        lines, _ = gate.compare_sets(old["baseline"], old["from_s0_golden"], broken["baseline"], broken["s0"], mapping)
        assert any(name in line and item in line for line in lines), (where, key)
    pictures = copy.deepcopy(old["from_s0b_pictures"])
    drawn = pictures["sets"]["app/tests/equality/recipes"]["recipes"][name]["pictures"]
    other = next(p for p in drawn if p != "plasmid_by_country")
    drawn[other]["rgba_sha256"] = drawn["plasmid_by_country"]["rgba_sha256"] = "0" * 64
    assert [line.split(" plot ")[1] for line in gate.compare_pictures(old["from_s0b_pictures"], pictures, {})] == [f"{other}: picture differs, was dropped or is new"]


def test_a_changed_gallery_picture_and_a_dropped_example_are_differences(old, mapping, found):
    broken = copy.deepcopy(found)
    names = sorted(broken["s0"]["gallery"])
    broken["s0"]["gallery"][names[0]]["picture"]["pixels_sha256"] = "0" * 64
    del broken["s0"]["gallery"][names[1]]
    lines, _ = gate.compare_sets(old["baseline"], old["from_s0_golden"], broken["baseline"], broken["s0"], mapping)
    assert any(names[0] in line and "picture" in line for line in lines) and any(names[1] in line for line in lines)


def test_a_dropped_step_of_a_migrated_place_is_seen_in_the_values(old, mapping, monkeypatch):
    """Break one migrated step on purpose (the plasmid named T2 loses its steps): the table the plot reads changes, so the gate sees it."""
    from app.modules.orchestrator import DataOrchestrator
    gb = gate._gb()
    assert "plasmid_counts:" in (ROOT / "testing" / "recipes" / "1_test_data_ST22_dummy.yaml").read_text(encoding="utf-8")
    original = DataOrchestrator.materialize_plot_table

    def without_rows(self, *args, **kwargs):
        return original(self, *args, **kwargs).head(1)

    DataOrchestrator.materialize_plot_table = without_rows
    try:
        monkeypatch.chdir(ROOT)
        record = gb.build_recipe("1_test_data_ST22_dummy", Path("testing/recipes"), True, True)
    finally:
        DataOrchestrator.materialize_plot_table = original
    lines, _ = gate.compare_recipe("testing/recipes", "1_test_data_ST22_dummy", old["baseline"]["recipes"]["1_test_data_ST22_dummy"], record, mapping)
    assert any("table read by" in line for line in lines)


def test_a_changed_plot_picture_and_a_dropped_plot_picture_are_differences(old):
    now = copy.deepcopy(old["from_s0b_pictures"])
    first = next(iter(now["sets"]["testing/recipes"]["recipes"].values()))["pictures"]
    plot = next(p for p, rec in first.items() if "rgba_sha256" in rec)
    first[plot]["rgba_sha256"] = "0" * 64
    other = next(iter(now["sets"]["app/tests/equality/recipes"]["recipes"].values()))["pictures"]
    del other[next(iter(other))]
    lines = gate.compare_pictures(old["from_s0b_pictures"], now, {})
    assert any(f"plot {plot}" in line for line in lines) and len(lines) == 2
