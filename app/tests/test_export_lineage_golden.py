"""The lineage of every plot of every shipped recipe is what it was before the functions moved out of blueprint_arch (BP-S21a, D-1136).

The golden file `golden/export_lineage.json` was recorded with the code at `blueprint_arch.data_analysis_recipe_navigator` (the
structure of each recipe: what the graph left out, its nodes, and the steps of every plot as the export writes them into its lineage
graph). A change of the moved code, or a recipe that is drawn differently, fails here.

The three staged copies of the demo recipe in `app/tests/equality/recipes/` were recorded again on 2026-12-20: compared with the old record, the only difference is the node
`T3:hits_no_hit_labelled`, which the staged copies now hold because they are made from the demo recipe, whose record already had it; every plot and every `left_out` is equal.

The golden file covers EVERY shipped recipe (the folders `_paths()` lists): a new or edited recipe fails until the file is regenerated. Check
the diff of the file first (a changed line must be a change you meant), then regenerate it from the project root:

    PYTHONPATH=. ./.venv/bin/python -c "import json, pathlib as P; import app.tests.test_export_lineage_golden as t; \\
    P.Path('app/tests/golden/export_lineage.json').write_text(json.dumps({str(P.Path(p).relative_to(t.ROOT)): t._record(p) for p in t._paths()}, indent=1, sort_keys=True), encoding='utf-8')"

(PYTHONPATH must also hold every `libs/*/src` folder when the libraries are not installed editable.)

# @deps
# consumes: libs/utils/src/utils/recipe_structure.py
# doc: .claude/design/studies/blueprint_2026-12/round2/design.md (S21a), .claude/knowledge/decision_ledger.md (D-1136)
# @end_deps
"""
import glob
import json
from pathlib import Path

import pytest

from utils.recipe_structure import build_plot_lineage, recipe_structure_of_file

ROOT = Path(__file__).resolve().parents[2]
GOLDEN = json.loads((Path(__file__).parent / "golden" / "export_lineage.json").read_text(encoding="utf-8"))


def _paths():
    return sorted(
        glob.glob(str(ROOT / "testing/recipes/*.yaml")) + glob.glob(str(ROOT / "testing/recipes/retest/*.yaml"))
        + glob.glob(str(ROOT / "assets/gallery_data/*/data_analysis_recipe.yaml"))
        + glob.glob(str(ROOT / "app/tests/equality/recipes/*.yaml"))
        + glob.glob(str(ROOT / "config/data_analysis_recipes/**/*.yaml"), recursive=True))


def _record(path):
    structure = recipe_structure_of_file(path)
    rec = {"left_out": [[x.path, x.message] for x in structure.left_out],
           "nodes": sorted(structure.graph.nodes()) if structure.graph else None, "plots": {}}
    if structure.graph:
        for pid in sorted(structure.graph.plots()):
            rec["plots"][pid] = build_plot_lineage(pid, path, structure)
    return json.loads(json.dumps(rec, default=str))


def test_the_golden_file_covers_the_demo_recipe_and_many_plots():
    assert "testing/recipes/1_test_data_ST22_dummy.yaml" in GOLDEN
    assert sum(len(r["plots"]) for r in GOLDEN.values()) >= 70


def test_no_shipped_recipe_is_missing_from_or_new_to_the_golden_file():
    found = {str(Path(p).relative_to(ROOT)) for p in _paths()}
    assert found == set(GOLDEN), (sorted(found - set(GOLDEN)), sorted(set(GOLDEN) - found))


@pytest.mark.parametrize("rel", sorted(GOLDEN))
def test_the_structure_and_the_lineage_of_every_plot_equal_the_golden_file(rel):
    assert _record(str(ROOT / rel)) == json.loads(json.dumps(GOLDEN[rel], default=str))
