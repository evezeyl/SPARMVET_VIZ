"""Every leaf of the recipe is a result, a table or a plot (D-1379): a source table with tier-2 steps that only a join reads, and the metadata's tier-2 steps, are built at
the opening and are among the tables the export writes. The export itself is tested in `test_export_unread_tables.py`.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_leaf_result_plan.py -q
"""
from app.handlers.export_handlers import tables_no_plot_reads
from app.modules.opening_build import collections_of, plan_places

STEP = {"steps": [{"action": "polars_head", "n": 1}]}


def raw(**with_t2):
    """Tables A, B and the metadata; a name given as `B=True` gets a named tier 2 `B_t2` with a step."""
    def body(name):
        held = {"tier1": {"steps": []}}
        if name in with_t2:
            held["tier2"] = {f"{name}_t2": {"from": name, **STEP}}
        return held
    return {"data_schemas": {"A": body("A"), "B": body("B")}, "metadata_schema": body("metadata_schema"),
            "joins": {"J": {"from": ["A", "B"], "tier1": {"steps": []}}},
            "analysis_groups": {"g": {"ui_label": "G", "plots": {"p": {"ui_label": "P", "from": "J"}}}}}


def test_a_table_only_a_join_reads_with_tier2_is_built_and_exported():
    recipe = raw(B=True)
    assert "B" in collections_of(recipe) and ("tier2", "B_t2", "B") in plan_places(recipe)
    assert "B" in tables_no_plot_reads(recipe)


def test_the_metadata_with_tier2_is_built_and_exported():
    recipe = raw(metadata_schema=True)
    assert "metadata_schema" in collections_of(recipe) and ("tier2", "metadata_schema_t2", "metadata_schema") in plan_places(recipe)
    assert "metadata_schema" in tables_no_plot_reads(recipe)


def test_no_tier2_means_no_tier2_place():
    assert not [p for p in plan_places(raw()) if p[0] == "tier2"]
