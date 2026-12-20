"""A small recipe in the form with `from:` and its data, for the tests of BLUEPRINT (messy data on purpose).

Tables T and metadata_schema; the joined table C reads `from: [T, metadata_schema]`; the named T2 `t_clean` reads T, the named T2 `c_clean` reads C, the named T3 `c_final`
reads `c_clean`; the plot p reads `c_final` (or `c_clean`, or C, when the steps of the places before it are not given).

# @deps
# consumes: libs/utils/src/utils/example_data.py
# consumed_by: app/tests/test_blueprint_preview_service.py, app/tests/test_blueprint_screen_model.py
# @end_deps
"""
import json
from pathlib import Path

from utils.example_data import example_data_text

# ids with a space and another case, NaN, missing values ("NA" and an empty cell), an id the metadata lacks (" s1") and one the data lacks ("s9")
T_DATA = ("sample_id\tgroup\tscore\n"
          " s1\tA\t1.5\nS2\tA\tNaN\ns3\tB\tNA\ns4\t\t4.0\ns5\tB\t\ns6\tC\t2.5\n")
M_DATA = "sample_id\tcountry\nS2\tNO\ns3\tSE\ns4\tNA\ns5\tDK\ns6\tNO\ns9\tFI\n"

KEEP_ALL = {"action": "modif_filter", "column": "sample_id", "op": "ne", "value": "never", "na": "keep"}
SORT_IDS = {"action": "polars_sort", "by": ["sample_id"], "maintain_order": True}
SORT_IDS_DOWN = {"action": "polars_sort", "by": ["sample_id"], "descending": True, "maintain_order": True}
JOIN_META = {"action": "polars_join", "right_ingredient": "metadata_schema", "on": ["sample_id"], "how": "left", "maintain_order": "left_right"}
SCORE_AT_LEAST = {"action": "modif_filter", "column": "score", "op": "ge", "value": 2.0, "na": "keep"}
NOT_GROUP_B = {"action": "modif_filter", "column": "group", "op": "ne", "value": "B", "na": "remove"}
DROP_NOPE = {"action": "polars_drop", "columns": ["no_such_column"]}
CAST_GROUP = {"action": "polars_cast", "columns": ["group"], "dtype": "Int64"}      # "A" does not fit
OLD_NAME = {"action": "mutate", "named_exprs": {"x": "pl.lit(1)"}}                 # an old action name, refused with the new one

CLEAN = dict(t1=[KEEP_ALL, SORT_IDS_DOWN], t2=[SCORE_AT_LEAST], c1=[JOIN_META, SORT_IDS], c2=[SCORE_AT_LEAST, SORT_IDS], p3=[NOT_GROUP_B])
BROKEN = {
    "a column typo in the tier 2 of the join": dict(CLEAN, c2=[SCORE_AT_LEAST, DROP_NOPE]),
    "a cast that does not fit in the tier 1 of the table": dict(CLEAN, t1=[KEEP_ALL, CAST_GROUP]),
    "a cast that does not fit in the tier 1 of the join": dict(CLEAN, c1=[JOIN_META, CAST_GROUP]),
    "an old action name in the tier 1 of the table": dict(CLEAN, t1=[KEEP_ALL, OLD_NAME]),
    "a tier-3 step on a missing column": dict(CLEAN, p3=[NOT_GROUP_B, DROP_NOPE]),
}


def _steps(steps) -> str:
    return json.dumps([{("'on'" if k == "on" else k): v for k, v in s.items()} for s in steps]).replace("\"'on'\"", "'on'")


def _place_text(label: str, source: str, steps) -> str:
    return f"{{ui_label: {label}, from: {source}, steps: {_steps(steps)}}}"


def recipe_text(t1=(), t2=(), c1=(), c2=(), p3=()) -> str:
    """The messy recipe in the form with `from:`: the named T2 t_clean on the table T, the named T2 c_clean and the named T3 c_final on the join C; the plot p reads c_final."""
    t_tier2 = f"    tier2:\n      t_clean: {_place_text('T clean', 'T', t2)}\n" if t2 else ""
    c_tier2 = f"    tier2:\n      c_clean: {_place_text('C clean', 'C', c2)}\n" if c2 else ""
    c_tier3 = f"    tier3:\n      c_final: {_place_text('C final', 'c_clean', p3)}\n" if p3 else ""
    source = "c_final" if p3 else ("c_clean" if c2 else "C")
    return f"""id: messy
spec_version: 1
info: {{ui_label: Messy}}
data_engine: python-polars
plot_engine: python-plotnine
data_schemas:
  T:
    ui_label: T
    source: {{type: local_tsv}}
    null_values: ["NA", ""]
    strip: false
    completion: {{marker: T_not_in_original_data, meaning: no result for this entity}}
    input_fields:
      sample_id: {{original_name: sample_id, type: String, ui_label: Sample, is_entity_id: true}}
      group: {{original_name: group, type: String, ui_label: Group}}
      score: {{original_name: score, type: Float64, ui_label: Score}}
    tier1: {{steps: {_steps(t1)}}}
{t_tier2}metadata_schema:
  ui_label: Metadata
  source: {{type: local_tsv}}
  null_values: []
  strip: false
  completion: {{marker: metadata_schema_not_in_original_data, meaning: no metadata for this entity}}
  input_fields:
    sample_id: {{original_name: sample_id, type: String, ui_label: Sample, is_entity_id: true}}
    country: {{original_name: country, type: String, ui_label: Country}}
  tier1: {{steps: []}}
joins:
  C:
    ui_label: C
    from: [T, metadata_schema]
    tier1: {{steps: {_steps(c1)}}}
{c_tier2}{c_tier3}analysis_groups:
  g:
    ui_label: G
    plots:
      p:
        ui_label: P
        from: {source}
        mapping: {{x: group}}
        layers:
          - name: plotnine_geom_bar
            params: {{}}
"""


def write_source(folder: Path, steps: dict, t_data: str = T_DATA, m_data: str = M_DATA, recipe_id: str = "messy") -> Path:
    """The recipe the user imports into BLUEPRINT: the recipe file, its example-data file and the data files beside it."""
    data = folder / "data"
    data.mkdir(parents=True, exist_ok=True)
    (data / "T.tsv").write_text(t_data)
    (data / "M.tsv").write_text(m_data)
    recipe = folder / f"{recipe_id}.yaml"
    recipe.write_text(recipe_text(**steps).replace("id: messy", f"id: {recipe_id}", 1))
    (folder / f"{recipe_id}.data.yaml").write_text(example_data_text(recipe_id, {"T": "data/T.tsv", "metadata_schema": "data/M.tsv"}))
    return recipe
