"""S0b of the `from:` keyword study: the pictures that the plot-component rename must not move.

`app/tests/golden/from_s0b_pictures.json` holds the decoded RGBA pixels (size and sha256) of the picture of every plot of the shipped recipe sets
(testing/recipes, its retest folder, the equality copies, the fixtures; some of them recorded as the failure they have today) drawn by the
app's own path at the standard size (960 x 600), and of the picture of the `yaml_example` of every registered plot component (with the exact twins). The 34 Gallery
pictures are in `from_s0_golden.json` (test_golden_s0.py). The table values hold the tables only: a rename that writes other arguments, or an exact
plotnine component with other defaults in place of a shortcut, moves a picture and no table, so this test compares pixels.

The test draws everything again (about 2.5 minutes, one drawing each) and fails when one picture moves. The baseline was drawn twice per picture and no picture
differed between the two drawings (seeds, ADR-090). When a picture is meant to move (a decision of Eve), regenerate and say why in the commit:
  PYTHONPATH=. ./.venv/bin/python assets/scripts/golden_baseline.py --pictures --out app/tests/golden/from_s0b_pictures.json
The components are keyed by their NEW name; the frozen S0b record (`app/tests/golden/s0_old_form/`, old names) is compared with this file by `test_golden_vs_s0.py`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_golden_s0b_pictures.py -q
"""
import copy
import importlib.util
import json
import os
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
BASELINE = ROOT / "app" / "tests" / "golden" / "from_s0b_pictures.json"


def _load_script():
    spec = importlib.util.spec_from_file_location("golden_baseline", ROOT / "assets" / "scripts" / "golden_baseline.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


gb = _load_script()


@pytest.fixture(scope="module")
def expected():
    return json.loads(BASELINE.read_text(encoding="utf-8"))


@pytest.fixture(scope="module")
def found(expected):
    """The pictures drawn now, for the recipes of the baseline only (a recipe of a folder that is not recorded, such as a private one, is never drawn)."""
    old = os.getcwd()
    os.chdir(ROOT)          # the set folders are relative to the project root
    try:
        out = {"versions": gb.library_versions(), "sets": {}}
        for folder, st in expected["sets"].items():
            recipes = {}
            for rid in st["recipes"]:
                record = gb.build_recipe(rid, Path(folder), True, False, True, drawings=1)
                recipes[rid] = {"load": record["load"]} if "load" in record else {"pictures": record["pictures"]}
            out["sets"][folder] = {"recipes": recipes}
        out["components"] = gb.build_component_pictures(drawings=1)
        return out
    finally:
        os.chdir(old)


def test_every_picture_is_pixel_identical(expected, found):
    assert gb.picture_differences(expected, found) == []


def test_the_baseline_covers_the_plots_and_the_components(expected):
    counts = {f: sum(len(r.get("pictures", {})) for r in st["recipes"].values()) for f, st in expected["sets"].items()}
    assert counts == {"testing/recipes": 30, "testing/recipes/retest": 5, "app/tests/equality/recipes": 9, "app/tests/fixtures": 1}     # 30: the demo recipe 22, the other testing recipes 8
    drawn = [p for st in expected["sets"].values() for r in st["recipes"].values() for p in r["pictures"].values() if "rgba_sha256" in p]
    assert len(drawn) == 42            # the three others are the failures recorded in from_s0_golden.json (bad_select, broken_header, simple_recipe)
    assert all((p["width"], p["height"]) == (960, 600) for p in drawn)
    assert not [p for p in drawn if p.get("deterministic") is False]
    assert len(expected["components"]) == 262          # 259 plus the exact plotnine_geom_jitter, plotnine_geom_sina and plotnine_stat_sina (commit c7a46ba56), added to the record on 2026-12-20; step_guide_label (a component that never worked) is removed
    assert len([c for c in expected["components"].values() if "rgba_sha256" in c]) == 261       # plotnine_scale_size_datetime is a twin that is not drawn; geom_smooth (loess) is drawn since scikit-misc is a dependency
    assert "rgba_sha256" in expected["components"]["plotnine_geom_smooth"], "plotnine_geom_smooth is judged: its default (loess) is drawn"
    assert "scikit-misc" in expected["versions"]
    assert not [c for c in expected["components"].values() if c.get("deterministic") is False]


# -- the comparison can fail (a test that cannot fail proves nothing) -----------------------------

def test_a_changed_plot_pixel_is_a_difference(expected):
    changed = copy.deepcopy(expected)
    for st in changed["sets"].values():
        for r in st["recipes"].values():
            for p in r.get("pictures", {}).values():
                if "rgba_sha256" in p:
                    p["rgba_sha256"] = "0" * 64
                    assert any("picture pixels differ" in line for line in gb.picture_differences(expected, changed))
                    return
    raise AssertionError("no picture in the record")


def test_a_changed_component_pixel_and_a_missing_component_are_differences(expected):
    changed = copy.deepcopy(expected)
    changed["components"]["plotnine_geom_point"]["rgba_sha256"] = "0" * 64
    del changed["components"]["plotnine_geom_line"]
    lines = gb.picture_differences(expected, changed)
    assert any("component plotnine_geom_point" in line for line in lines) and any("component plotnine_geom_line: not drawn now" in line for line in lines)


def _patch_geom_defaults(monkeypatch, name, extra):
    """Break the code once: the component draws with one more default, as a rename that writes other arguments would."""
    from viz_factory import registry
    original = registry.PLOT_COMPONENTS[name]

    def changed(plot, spec):
        return original(plot, {**spec, **extra})

    monkeypatch.setitem(registry.PLOT_COMPONENTS, name, changed)
    registry._CHECKED.pop(name, None)
    monkeypatch.setattr(registry, "_CHECKED", {k: v for k, v in registry._CHECKED.items() if k != name})


def test_a_changed_component_default_is_seen_in_the_example_picture(expected, monkeypatch):
    _patch_geom_defaults(monkeypatch, "plotnine_geom_point", {"size": 9})
    now = gb.build_component_pictures(drawings=1, only=["plotnine_geom_point", "plotnine_geom_line"])
    lines = gb.picture_differences({"versions": expected["versions"], "components": {k: expected["components"][k] for k in now}},
                                   {"versions": expected["versions"], "components": now})
    assert lines == ["component plotnine_geom_point: picture pixels differ"], lines


def test_a_changed_component_default_is_seen_in_a_recipe_picture(expected, monkeypatch):
    _patch_geom_defaults(monkeypatch, "plotnine_geom_bar", {"alpha": 0.3})
    monkeypatch.chdir(ROOT)
    record = gb.build_recipe("3_test_no_joins", Path("testing/recipes"), True, False, True, drawings=1)
    exp = expected["sets"]["testing/recipes"]["recipes"]["3_test_no_joins"]["pictures"]
    assert gb.picture_differences({"sets": {"x": {"recipes": {"r": {"pictures": exp}}}}},
                                  {"sets": {"x": {"recipes": {"r": {"pictures": record["pictures"]}}}}}) \
        == [f"x r plot {pid}: picture pixels differ" for pid in exp]


def test_the_standard_size_is_part_of_the_comparison():
    base = {"width": 960, "height": 600, "rgba_sha256": "a"}
    other = {"width": 800, "height": 600, "rgba_sha256": "a"}
    mk = lambda p: {"versions": {}, "components": {"c": p}}
    assert gb.picture_differences(mk(base), mk(other)) == ["component c: picture pixels differ (size 960x600 -> 800x600)"]
