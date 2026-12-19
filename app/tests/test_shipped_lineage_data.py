"""The lineage data over every shipped recipe.

Moved from libs/utils/tests/test_lineage_data.py (D-0801, M751 point 2a): these tests read the shipped app recipes, data or examples, so they belong to the app and not to the library.
"""
import glob
import json
from pathlib import Path
import pytest
from utils import recipe_tiers
from utils.audit_copy import AuditCopyError, add_step, integrity_errors, start_audit
from utils.lineage_data import lineage_of, step_line
from utils.plan_book import Plan, PlanBook, PlanFailure
from utils.recipe_graph import RecipeGraphError, build_graph
from utils.recipe_loader import load_recipe

META = recipe_tiers.METADATA_SCHEMA


def ids(lineage, kind=None):
    return [n.id for n in lineage.nodes if kind is None or n.kind == kind]


ROOT = Path(__file__).resolve().parents[2]


SHIPPED = sorted(glob.glob(str(ROOT / "testing" / "recipes" / "*.yaml")) + glob.glob(str(ROOT / "testing" / "recipes" / "retest" / "*.yaml")) + glob.glob(str(ROOT / "assets" / "gallery_data" / "*" / "data_analysis_recipe.yaml"))
                 + glob.glob(str(ROOT / "app" / "tests" / "equality" / "recipes" / "*.yaml")))


@pytest.mark.parametrize("path", SHIPPED, ids=lambda p: str(Path(p).relative_to(ROOT)))
def test_the_lineage_runs_on_every_shipped_recipe_and_is_whole(path):
    raw, _ = load_recipe(path)
    if not raw:
        pytest.skip("the file holds no recipe")
    lin = lineage_of(raw)
    known = set(ids(lin))
    assert all(a in known and b in known for a, b in lin.edges)                         # every arrow end is a node
    assert not any(i.startswith("DS:") or i.split(":", 1)[1] == META for i in known)    # no file, no metadata
    graph = build_graph(raw)
    assert [n.name for n in lin.nodes if n.kind == "P"] == graph.plots()               # every plot is a node
    assert set(lin.reach) == {n.id for n in lin.nodes if n.choosable}
    assert set(graph.places()) >= set(lin.reach) - {n.id for n in lin.nodes if n.kind == "T2" and not n.choosable}
    for place, reach in lin.reach.items():
        assert reach.results and all(reach.paths[r] for r in reach.results)             # a place reaches itself or something, by at least one path
    parents_of = {c: [p for p, x in lin.edges if x == c] for c in known}
    for node in lin.nodes:
        if node.kind == "P" or node.table_kind == "joined":
            expected = [graph.node(p).name for p in graph.parents(node.id) if graph.node(p).name != META]
            assert len(parents_of[node.id]) >= (1 if expected else 0) or node.brings_metadata
    assert sorted(n for c in lin.components for n in c.nodes) == sorted(known)          # the components partition the nodes
    json.dumps(lin.to_dict())
