"""A small staged recipe in the `from:` form, shared by the HOME tests that need a real world (it replaces `Tier3World` of the old `test_tier3_reader.py`).

Table T (5 rows, scores 1 to 5, groups A A B B B), the join C that reads it, and two plots on C:
- `p_steps` reads the named T3 `p_steps_t3` of C (its own steps: `tier3`); with `tier3=None` it reads the place before (the named T2 `c_t2`, or the table C when `tier2` is empty);
- `p_plain` reads the named T2 `c_t2` when `tier2` has steps, else the table C.
A plot holds no steps (D-1425); the steps of a plot's table are the steps of the named place it reads.

# @deps
# provides: class:Tier3World, constant:KEEP_FROM_3, constant:KEEP_UP_TO_4, constant:KEEP_FROM_2, constant:DROP_GROUP, constant:DATA, function:ids
# consumes: app/modules/orchestrator.py (DataOrchestrator), libs/utils/src/utils/table_keys.py
# consumed_by: app/tests/home_harness.py, app/tests/test_plot_table_reader.py, app/tests/test_opening_handler.py, app/tests/test_opening_failures.py, app/tests/test_shared_build_parts.py
# @end_deps
"""
import json
from pathlib import Path

import polars as pl

from app.modules.orchestrator import DataOrchestrator
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe

KEEP_FROM_3 = {"action": "modif_filter", "column": "score", "op": "ge", "value": 3, "na": "remove"}
KEEP_UP_TO_4 = {"action": "modif_filter", "column": "score", "op": "le", "value": 4, "na": "remove"}
KEEP_FROM_2 = {"action": "modif_filter", "column": "score", "op": "ge", "value": 2, "na": "remove"}
DROP_GROUP = {"action": "polars_drop", "columns": ["group"]}
DATA = "sample_id\tgroup\tscore\ns1\tA\t1\ns2\tA\t2\ns3\tB\t3\ns4\tB\t4\ns5\tB\t5\n"

T2_ID = "c_t2"
T3_ID = "p_steps_t3"


def ids(frame: pl.DataFrame) -> list:
    return sorted(frame["sample_id"].to_list())


class Tier3World:
    """The staged recipe above. `tier2` is the list of steps of the named T2 `c_t2` of C (none: no named T2). `tier3` is the list of steps of the named T3 `p_steps_t3` (None: no named T3;
    a named T3 needs a named T2, so an empty one is written when `tier2` is empty, D-1470). `tier3_engine` is the `data_engine` written on that named T3."""

    def __init__(self, root: Path, *, tier2=(), tier3=(KEEP_FROM_3, DROP_GROUP), tier3_engine=None, plot_engine_on_entry=None):
        self.root = root
        self.data_dir = root / "data"
        self.data_analysis_recipes_dir = root / "data_analysis_recipes"
        self.anchors = root / "user" / "anchors"
        for d in (self.data_dir, self.data_analysis_recipes_dir, self.anchors):
            d.mkdir(parents=True, exist_ok=True)
        self.data_file = self.data_dir / "T.tsv"
        self.write_data(DATA)
        self.write(tier2=tier2, tier3=tier3, tier3_engine=tier3_engine, plot_engine_on_entry=plot_engine_on_entry)
        self.orch = DataOrchestrator(self.data_analysis_recipes_dir, example_base=root)      # W5: the file is named in the example-data file, relative to the recipe's folder (D-1148)

    def write_data(self, text: str) -> None:
        self.data_file.write_text(text)

    def write(self, *, tier2=(), tier3=(KEEP_FROM_3, DROP_GROUP), tier3_engine=None, plot_engine_on_entry=None, recipe_plot_engine="python-plotnine") -> None:
        has_t2 = bool(tier2) or tier3 is not None
        t2_text = f"    tier2:\n      {T2_ID}: {{ui_label: C second tier, from: C, steps: {json.dumps(list(tier2))}}}\n" if has_t2 else ""
        engine = f", data_engine: {tier3_engine}" if tier3_engine else ""
        t3_text = f"    tier3:\n      {T3_ID}: {{ui_label: Own steps of p_steps, from: {T2_ID}, steps: {json.dumps(list(tier3))}{engine}}}\n" if tier3 is not None else ""
        before = T2_ID if has_t2 else "C"
        steps_from = T3_ID if tier3 is not None else before
        plain_from = T2_ID if tier2 else "C"
        plot_engine_line = f"        plot_engine: {plot_engine_on_entry}\n" if plot_engine_on_entry else ""
        (self.data_analysis_recipes_dir / "tiny.data.yaml").write_text(f"recipe_id: tiny\ntables:\n  T: {{path: ../data/{self.data_file.name}}}\n")
        (self.data_analysis_recipes_dir / "tiny.yaml").write_text(f"""id: tiny
info: {{ui_label: Tiny}}
data_engine: python-polars
plot_engine: {recipe_plot_engine}
data_schemas:
  T:
    source: {{type: local_tsv}}
    null_values: []
    strip: false
    completion: {{marker: T_not_in_original_data, meaning: no result for this entity}}
    input_fields:
      sample_id: {{original_name: sample_id, type: String, ui_label: Sample, is_entity_id: true}}
      group: {{original_name: group, type: String, ui_label: Group}}
      score: {{original_name: score, type: Int64, ui_label: Score}}
    tier1: {{steps: []}}
joins:
  C:
    from: [T]
    tier1: {{steps: []}}
{t2_text}{t3_text}analysis_groups:
  g:
    ui_label: G
    plots:
      p_steps:
{plot_engine_line}        ui_label: With steps
        description: The plot that has steps of its own before it.
        from: {steps_from}
        mapping: {{x: sample_id}}
        layers:
          - name: plotnine_geom_bar
            params: {{}}
      p_plain:
        ui_label: Plain
        description: The plot that has none.
        from: {plain_from}
        mapping: {{x: group}}
        layers:
          - name: plotnine_geom_bar
            params: {{}}
""")
        clear_data_analysis_recipe_cache()

    def keys(self):
        return self.orch.compute_data_analysis_recipe_keys("tiny")

    def table(self, plot_id: str) -> pl.DataFrame:
        return self.orch.materialize_plot_table("tiny", plot_id, self.anchors, keys=self.keys()).collect()

    def raw(self) -> dict:
        return load_data_analysis_recipe(self.data_analysis_recipes_dir / "tiny.yaml").raw
