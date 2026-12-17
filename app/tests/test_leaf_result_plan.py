"""Every leaf of the recipe is a result, a table or a plot (D-1379): a source table with tier-2 steps that only a join reads, and the metadata's tier-2 steps, are built at
the opening and are among the tables the export writes. The export itself is tested in `test_export_unread_tables.py`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_leaf_result_plan.py -q
"""
from app.handlers.export_handlers import tables_no_plot_reads
from app.modules.opening_build import collections_of, plan_places

STEP = {"steps": [{"action": "polars_head", "n": 1}]}


def raw(**tier2):
    body = lambda name: {"tier1": {"steps": []}, **({"tier2": STEP} if name in tier2 else {})}
    return {"data_schemas": {"A": body("A"), "B": body("B")}, "metadata_schema": body("metadata_schema"),
            "joins": {"J": {"ingredients": [{"dataset_id": "B"}], "tier1": {"steps": []}}},
            "analysis_groups": {"g": {"plots": {"p": {"target_dataset": "J"}}}}}


def test_a_table_only_a_join_reads_with_tier2_is_built_and_exported():
    recipe = raw(B=True)
    assert "B" in collections_of(recipe) and ("tier2", "B", None) in plan_places(recipe)
    assert "B" in tables_no_plot_reads(recipe)


def test_the_metadata_with_tier2_is_built_and_exported():
    recipe = raw(metadata_schema=True)
    assert "metadata_schema" in collections_of(recipe) and ("tier2", "metadata_schema", None) in plan_places(recipe)
    assert "metadata_schema" in tables_no_plot_reads(recipe)


def test_no_tier2_means_no_tier2_place():
    assert not [p for p in plan_places(raw()) if p[0] == "tier2"]
