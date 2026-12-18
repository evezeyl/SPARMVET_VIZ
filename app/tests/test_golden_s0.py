"""S0 of the `from:` keyword study: the golden values that the later slices must reproduce exactly.

`app/tests/golden/baseline.json` (testing/recipes) and `app/tests/golden/from_s0_golden.json` (the retest and equality recipes and the 34 Gallery
bundles) hold, per plot, the table it reads today (own T3, else T2, else T1: place, rows, columns, sha256 with the row order), every T1 and T2 table
and the decoded pixels of every Gallery picture. This test rebuilds them and fails when one value moves. When a value is meant to move (a decision of
Eve), regenerate and say why in the commit:
  PYTHONPATH=. ./.venv/bin/python assets/scripts/golden_baseline.py --out app/tests/golden/baseline.json
  PYTHONPATH=. ./.venv/bin/python assets/scripts/golden_baseline.py --set testing/recipes/retest --set app/tests/equality/recipes --set app/tests/fixtures --gallery --out app/tests/golden/from_s0_golden.json

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_golden_s0.py -q
"""
import copy
import importlib.util
import json
from pathlib import Path

import polars as pl
import pytest

from app.modules.orchestrator import DataOrchestrator

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / "app" / "tests" / "golden" / "baseline.json"
S0 = ROOT / "app" / "tests" / "golden" / "from_s0_golden.json"
WAITS_FOR_S4 = pytest.mark.xfail(strict=True, reason="FROM-KEYWORD-FORMAT S4: the recipes are still in the form before from: and the spec refuses them (F02, F06; VisualizationError: 'target_dataset' is not a key of a plot spec); S4 rewrites them, then remove this mark")
SETS = ["testing/recipes/retest", "app/tests/equality/recipes", "app/tests/fixtures"]


def _load_script():
    spec = importlib.util.spec_from_file_location("golden_baseline", ROOT / "assets" / "scripts" / "golden_baseline.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gb = _load_script()


@pytest.fixture(scope="module")
def expected_s0():
    return json.loads(S0.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def found_s0():
    import os
    old = os.getcwd()
    os.chdir(ROOT)          # the set folders are relative to the project root
    try:
        return gb.build_sets([Path(f) for f in SETS], Path("assets/gallery_data"))
    finally:
        os.chdir(old)


# -- the values are still the same -------------------------------------------------------------

@WAITS_FOR_S4
def test_the_testing_recipes_read_the_same_tables(tmp_path):
    expected = json.loads(BASELINE.read_text(encoding="utf-8"))
    ids = sorted(expected["recipes"])
    found = gb.build(ROOT / "testing" / "recipes", ids, with_plots=True)
    assert gb.differences(expected, found) == []


def test_every_plot_of_the_testing_recipes_has_its_read_table_recorded():
    expected = json.loads(BASELINE.read_text(encoding="utf-8"))
    for rid, rec in expected["recipes"].items():
        if "load" in rec:
            continue
        assert set(rec["reads"]) == set(rec["plots"]), rid
        for plot_id, read in rec["reads"].items():
            assert read.get("place") in ("T1", "T2", "T3 own") or "error" in read, (rid, plot_id)


@WAITS_FOR_S4
def test_the_s0_golden_values_did_not_move(expected_s0, found_s0):
    assert gb.differences_sets(expected_s0, found_s0) == []


def test_the_s0_file_covers_the_sets_and_all_34_gallery_bundles(expected_s0):
    assert sorted(expected_s0["sets"]) == sorted(SETS)
    assert len(expected_s0["gallery"]) == 34
    assert not [n for n, v in expected_s0["gallery"].items() if "error" in v]
    assert all(v["picture"]["pixels_sha256"] for v in expected_s0["gallery"].values() if "error" not in v)


# -- the comparison can fail (a test that cannot fail proves nothing) -----------------------------

def _first_read(record):
    for folder, st in record["sets"].items():
        for rid, rec in st["recipes"].items():
            for plot_id, read in rec.get("reads", {}).items():
                if "sha256" in read:
                    return folder, rid, plot_id
    raise AssertionError("no read table in the record")


def test_a_changed_read_table_hash_is_a_difference(expected_s0):
    changed = copy.deepcopy(expected_s0)
    folder, rid, plot_id = _first_read(changed)
    changed["sets"][folder]["recipes"][rid]["reads"][plot_id]["sha256"] = "0" * 64
    found = gb.differences_sets(expected_s0, changed)
    assert any(f"reads {plot_id}" in line for line in found), found


def test_a_changed_read_place_is_a_difference(expected_s0):
    changed = copy.deepcopy(expected_s0)
    folder, rid, plot_id = _first_read(changed)
    changed["sets"][folder]["recipes"][rid]["reads"][plot_id]["place"] = "not a place"
    found = gb.differences_sets(expected_s0, changed)
    assert any("place" in line for line in found), found


def test_a_changed_t2_table_is_a_difference(expected_s0):
    changed = copy.deepcopy(expected_s0)
    for st in changed["sets"].values():
        for rec in st["recipes"].values():
            for table in rec.get("t2", {}).values():
                if "sha256" in table:
                    table["rows"] += 1
                    assert any("t2" in line for line in gb.differences_sets(expected_s0, changed))
                    return
    raise AssertionError("no T2 table in the record")


def test_a_changed_picture_pixel_is_a_difference(expected_s0):
    changed = copy.deepcopy(expected_s0)
    name = sorted(changed["gallery"])[0]
    changed["gallery"][name]["picture"]["pixels_sha256"] = "0" * 64
    assert any(name in line and "picture" in line for line in gb.differences_sets(expected_s0, changed))


def test_a_missing_gallery_bundle_is_a_difference(expected_s0):
    changed = copy.deepcopy(expected_s0)
    del changed["gallery"][sorted(changed["gallery"])[0]]
    assert gb.differences_sets(expected_s0, changed)


def test_a_changed_row_order_in_the_engine_is_seen(expected_s0, monkeypatch):
    """Break the code once: the table every plot reads comes back in reverse row order; the comparison must see it."""
    original = DataOrchestrator.materialize_tier3

    def reversed_rows(self, *args, **kwargs):
        return original(self, *args, **kwargs).reverse()

    monkeypatch.setattr(DataOrchestrator, "materialize_tier3", reversed_rows)
    monkeypatch.chdir(ROOT)
    found = gb.build_sets([Path(SETS[0])], None)
    broken = gb.differences_sets({"versions": expected_s0["versions"], "polars": expected_s0["polars"],
                                  "sets": {SETS[0]: expected_s0["sets"][SETS[0]]}}, found)
    assert any("reads" in line for line in broken), broken


def test_table_record_hash_follows_row_order():
    frame = pl.DataFrame({"x": [1, 2, 3]})
    assert gb.table_record(frame)["sha256"] != gb.table_record(frame.reverse())["sha256"]
