"""The lineage trace reads a recipe once when the caller passes the structure it built (the export lineage).

Held here:
- with a passed structure the plot lineage is exactly what it is without one, on every shipped recipe;
- tracing every plot of a recipe with one passed structure loads the recipe once (the structure build); without it, once per plot;
- nothing is cached by file name: the structure is an object the caller passes (no test needed: there is no cache to go stale).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_structure_passed_once.py -q

# @deps
# consumes: libs/utils/src/utils/recipe_structure.py, app/modules/export_lineage.py
# doc: .claude/knowledge/decision_ledger.md (D-0031)
# @end_deps
"""
import glob
from pathlib import Path

import pytest

from utils import recipe_structure as navigator
from utils.recipe_structure import build_plot_lineage, recipe_structure_of_file

ROOT = Path(__file__).resolve().parents[2]

SHIPPED = sorted(
    glob.glob(str(ROOT / "testing" / "recipes" / "*.yaml")) + glob.glob(str(ROOT / "testing" / "recipes" / "retest" / "*.yaml"))
    + glob.glob(str(ROOT / "assets" / "gallery_data" / "*" / "data_analysis_recipe.yaml"))
    + glob.glob(str(ROOT / "app" / "tests" / "equality" / "recipes" / "*.yaml")))
SHIPPED = [p for p in SHIPPED if "analysis_groups" in Path(p).read_text(encoding="utf-8", errors="replace")]


def plot_ids(path):
    import yaml
    ids = []
    try:
        raw = open(path, encoding="utf-8").read()
        class L(yaml.SafeLoader):
            pass
        L.add_constructor("!include", lambda loader, node: None)
        t = yaml.load(raw, Loader=L)
        for g in (t.get("analysis_groups") or {}).values():
            if isinstance(g, dict):
                ids += list((g.get("plots") or {}).keys())
    except Exception:
        pass
    return ids


@pytest.mark.parametrize("path", SHIPPED)
def test_same_output_with_passed_structure(path):
    structure = recipe_structure_of_file(path)
    for pid in plot_ids(path):
        assert build_plot_lineage(pid, path) == build_plot_lineage(pid, path, structure)


def test_the_loader_runs_once_for_all_plots(monkeypatch):
    path = next(p for p in SHIPPED if p.endswith("recipes/1_test_data_ST22_dummy.yaml"))   # the shipped recipe, not the staged copies of the equality check (their names start the same way since 2026-11-29)
    ids = plot_ids(path)
    assert len(ids) > 3
    calls = []
    real = navigator.load_recipe
    monkeypatch.setattr(navigator, "load_recipe", lambda *a, **k: (calls.append(1), real(*a, **k))[1])
    structure = recipe_structure_of_file(path)
    for pid in ids:
        assert build_plot_lineage(pid, path, structure)
    assert len(calls) == 1
    calls.clear()
    for pid in ids:
        build_plot_lineage(pid, path)
    assert len(calls) == len(ids)


def test_the_export_lineage_reads_the_recipe_file_once_whatever_the_number_of_plots(monkeypatch):
    from app.modules.export_lineage import lineage_of_recipe
    path = next(p for p in SHIPPED if p.endswith("recipes/1_test_data_ST22_dummy.yaml"))
    ids = plot_ids(path)
    structure = recipe_structure_of_file(path)
    reads = []
    real = Path.read_text
    monkeypatch.setattr(Path, "read_text", lambda self, *a, **k: (reads.append(str(self)), real(self, *a, **k))[1])
    nodes, edges, per_plot = lineage_of_recipe(structure, path, ids)
    assert len(per_plot) == len(ids) > 3 and nodes and edges
    assert reads.count(path) == 1, f"the recipe file was read {reads.count(path)} times for {len(ids)} plots"
