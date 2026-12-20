"""from_s5_world.py - a recipe with data in the `from:` form for the tests of the HOME readers (FROM-KEYWORD-FORMAT, slice S5).

# @deps
# consumes: app/modules/orchestrator.py (DataOrchestrator)
# consumed_by: app/tests/test_audit_run_places.py, app/tests/test_audit_run_promises.py, app/tests/test_condition_fits_by_type.py, app/tests/test_plan_composer_audit.py, app/tests/test_plan_composer_places.py, app/tests/test_removed_step_recompute.py, app/tests/test_steps_for_one_plot_build.py
# @end_deps

`FromWorld` has two source tables, T (5 rows, its tier 1 keeps score <= 4) and M (5 rows), a join J (`from: [T, M]`), a named T2 `j2` of J (keeps score >= 2), a named T3 `j3` that
reads `j2` (keeps score >= 3 and drops `site`), and the plots `p_table` (reads T), `p_join` (reads j2), `p_steps` and `p_steps2` (both read the named T3 j3: a shared place, D-1466).
"""
import json
from pathlib import Path

from app.modules.orchestrator import DataOrchestrator

DATA_T = "sample_id\tgroup\tscore\ns1\tA\t1\ns2\tA\t2\ns3\tB\t3\ns4\tB\t4\ns5\tB\t5\n"
DATA_M = "sample_id\tsite\ns1\tx\ns2\tx\ns3\ty\ns4\ty\ns5\ty\n"


class FromWorld:
    def __init__(self, root: Path) -> None:
        self.root = Path(root)
        self.data_dir = self.root / "data"
        self.data_analysis_recipes_dir = self.root / "data_analysis_recipes"
        self.anchors = self.root / "user" / "anchors"
        for folder in (self.data_dir, self.data_analysis_recipes_dir, self.anchors):
            folder.mkdir(parents=True, exist_ok=True)
        self.data_file = self.data_dir / "T.tsv"
        self.data_file.write_text(DATA_T)
        self.write_view_recipe()
        self.orch = DataOrchestrator(self.data_analysis_recipes_dir, example_base=self.root)

    def write_view_recipe(self, extra_source: str = "") -> None:
        from utils.table_keys import clear_data_analysis_recipe_cache
        (self.data_dir / "M.tsv").write_text(DATA_M)
        (self.data_analysis_recipes_dir / "tiny.yaml").write_text(f"""id: tiny
info: {{ui_label: Tiny}}
spec_version: 1
data_engine: python-polars
plot_engine: python-plotnine
data_schemas:
  T:
    ui_label: Table T
    source: {{type: local_tsv}}
    null_values: []
    strip: false
    completion: {{marker: T_not_in_original_data, meaning: no result for this entity}}
    input_fields:
      sample_id: {{original_name: sample_id, type: String, ui_label: Sample, is_entity_id: true}}
      group: {{original_name: group, type: String, ui_label: Group}}
      score: {{original_name: score, type: Int64, ui_label: Score}}
    tier1: {{steps: [{json.dumps({"action": "modif_filter", "column": "score", "op": "le", "value": 4, "na": "remove"})}]}}
  M:
    ui_label: Table M
    source: {{type: local_tsv}}
    null_values: []
    strip: false
    completion: {{marker: M_not_in_original_data, meaning: no result for this entity}}
    input_fields:
      sample_id: {{original_name: sample_id, type: String, ui_label: Sample, is_entity_id: true}}
      site: {{original_name: site, type: String, ui_label: Site}}
    tier1: {{steps: []}}
joins:
  J:
    ui_label: Join J
    from: [T, M]
    tier1: {{steps: [{json.dumps({"action": "polars_join", "right_ingredient": "M", "on": ["sample_id"], "how": "left", "maintain_order": "left_right"})}]}}
    tier2:
      j2:
        ui_label: Score at least 2
        from: J
        steps: {json.dumps([{"action": "modif_filter", "column": "score", "op": "ge", "value": 2, "na": "remove"}])}
    tier3:
      j3:
        ui_label: Score at least 3 without site
        from: j2
        steps: {json.dumps([{"action": "modif_filter", "column": "score", "op": "ge", "value": 3, "na": "remove"}, {"action": "polars_drop", "columns": ["site"]}])}
analysis_groups:
  g:
    ui_label: G
    plots:
      p_table:
        ui_label: On a table
        from: T
        mapping: {{x: group}}
        layers: [{{name: plotnine_geom_bar, params: {{}}}}]
      p_join:
        ui_label: On the named T2
        from: j2
        mapping: {{x: group}}
        layers: [{{name: plotnine_geom_bar, params: {{}}}}]
      p_steps:
        ui_label: On the named T3
        from: j3
        mapping: {{x: sample_id}}
        layers: [{{name: plotnine_geom_bar, params: {{}}}}]
      p_steps2:
        ui_label: On the named T3, second
        from: j3
        mapping: {{x: sample_id}}
        layers: [{{name: plotnine_geom_bar, params: {{}}}}]
""")
        (self.data_analysis_recipes_dir / "tiny.data.yaml").write_text("recipe_id: tiny\ntables:\n  T: {path: ../data/T.tsv}\n  M: {path: ../data/M.tsv}\n")
        clear_data_analysis_recipe_cache()
