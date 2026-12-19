"""Source shows the file as read, whatever audit steps exist (review of S5, finding: no test guarded the Source choice in Audit mode).

The real `home_theater.define_server` runs headless (`app/tests/home_harness.py`). The recipe has a data table T, a look-up table L (`additional_datasets_schemas`) and the metadata MD, joined into J,
and committed audit steps at the tier 1 of T and of L. In Audit mode the file node `DS:<table>` is shown, in Exploration the data choice Source: in both the table must be the file as read (columns and
values, compared as text), never an audited table and never a table with a tier-1 step of the recipe. A control shows that the audit steps DO change the tier-1 tables, so the test can fail.

Mutation index (each seen failing): MUTATION S1 `table_for` returns the audited table for Source; MUTATION S2 `Readers.source` of home_theater reads the place instead of the file.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_source_is_the_file_as_read.py -q
"""
import json

import polars as pl
import pytest
from shiny import reactive

from app.tests.audit_nodes import audit_state, filter_nodes
from app.tests.home_harness import Home, ViewWorld
from app.tests.listed_data import list_data
from utils.table_keys import clear_data_analysis_recipe_cache

AUDIT = ("interactivity_enabled", "t3_sandbox_enabled", "comparison_mode_enabled", "session_management_enabled", "export_enabled")
FILES = {
    "T": "sample_id\tgroup\tscore\ns1\tA\t1\ns2\tA\t2\ns3\tB\t3\ns4\tB\t4\ns5\tB\t5\n",
    "L": "group\tlabel\nA\tfirst\nB\tsecond\nC\tunused\n",
    "MD": "sample_id\tsite\ns1\tx\ns2\tx\ns3\ty\ns4\ty\ns5\ty\ns6\tz\n",
}


def field(name, kind="String", **extra):
    return f"      {name}: {json.dumps({'original_name': name, 'type': kind, 'ui_label': name, **extra})}\n"


class SourceWorld(ViewWorld):
    """T (tier 1 keeps score <= 4), the look-up L (tier 1 drops the group C), the metadata MD, and the join J of the three."""

    def write_view_recipe(self, extra_source=""):
        for name, text in FILES.items():
            (self.data_dir / f"{name}.tsv").write_text(text)
        step = json.dumps
        (self.data_analysis_recipes_dir / "tiny.yaml").write_text(f"""id: tiny
info: {{ui_label: Tiny}}
data_engine: python-polars
plot_engine: python-plotnine
data_schemas:
  T:
    source: {{type: local_tsv, path: {self.data_dir / "T.tsv"}}}
    null_values: []
    strip: false
    completion: {{marker: T_not_in_original_data, meaning: no result for this entity}}
    input_fields:
{field("sample_id", is_entity_id=True)}{field("group")}{field("score", "Int64")}    tier1: {{steps: [{step({"action": "modif_filter", "column": "score", "op": "le", "value": 4, "na": "remove"})}]}}
additional_datasets_schemas:
  L:
    source: {{type: local_tsv, path: {self.data_dir / "L.tsv"}}}
    null_values: []
    strip: false
    input_fields:
{field("group")}{field("label")}    tier1: {{steps: [{step({"action": "modif_filter", "column": "group", "op": "ne", "value": "C", "na": "remove"})}]}}
metadata_schema:
  source: {{type: local_tsv, path: {self.data_dir / "MD.tsv"}}}
  null_values: []
  strip: false
  completion: {{marker: MD_not_in_original_data, meaning: no result for this entity}}
  input_fields:
{field("sample_id", is_entity_id=True)}{field("site")}  tier1: {{steps: []}}
joins:
  J:
    from: [T, metadata_schema, L]
    tier1: {{steps: [{step({"action": "polars_join", "right_ingredient": "metadata_schema", "on": ["sample_id"], "how": "left", "maintain_order": "left_right"})}, {step({"action": "polars_join", "right_ingredient": "L", "on": ["group"], "how": "left", "maintain_order": "left_right"})}]}}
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
        ui_label: On a join
        from: J
        mapping: {{x: group}}
        layers: [{{name: plotnine_geom_bar, params: {{}}}}]
""")
        list_data(self.data_analysis_recipes_dir / "tiny.yaml", base=self.data_dir)
        clear_data_analysis_recipe_cache()


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


@pytest.fixture
def world(tmp_path):
    return SourceWorld(tmp_path)


def steps_state():
    """Committed audit steps at the tier 1 of the data table T and of the look-up L."""
    at_t = audit_state("p_join", filter_nodes([{"column": "score", "op": "le", "value": 2, "dtype": "Int64", "na": "remove"}]), place="T1:T")["audit_pipeline"]
    at_l = audit_state("p_join", filter_nodes([{"column": "label", "op": "ne", "value": "first", "dtype": "String", "na": "remove"}]), place="T1:L")["audit_pipeline"]
    return {"audit_pipeline": at_t + at_l}


def as_text(frame: pl.DataFrame) -> list:
    return frame.cast(pl.String).to_dicts()


def the_file(name: str) -> list:
    lines = [line.split("\t") for line in FILES[name].strip().split("\n")]
    return [dict(zip(lines[0], row)) for row in lines[1:]]


def preview(home: Home) -> pl.DataFrame:
    with reactive.isolate():
        return home.outputs["home_data_preview"]().data


TABLES = [("T", "T"), ("L", "L"), ("MD", "metadata_schema")]


@pytest.mark.parametrize("name,table", TABLES)
def test_source_in_audit_mode_is_the_file_as_read_whatever_steps_exist(world, monkeypatch, name, table):
    home = Home(world, monkeypatch, flags=AUDIT, mode="audit", home_state=steps_state(), subtab="subtab_p_join")
    home.show(f"DS:{table}")
    assert as_text(preview(home)) == the_file(name)


@pytest.mark.parametrize("name,table", TABLES)
def test_source_in_exploration_is_the_file_as_read_whatever_steps_exist(world, monkeypatch, name, table):
    home = Home(world, monkeypatch, flags=AUDIT, mode="exploration", home_state=steps_state(), subtab="subtab_p_join", view="SRC", source=table)
    home.set(view="SRC", source=table)
    assert as_text(preview(home)) == the_file(name)


def test_control_the_audit_steps_do_change_the_tier_1_tables_so_the_test_above_can_fail(world, monkeypatch):
    home = Home(world, monkeypatch, flags=AUDIT, mode="audit", home_state=steps_state(), subtab="subtab_p_join")
    home.show("T1:T")
    assert sorted(preview(home)["sample_id"].to_list()) == ["s1", "s2"], "the audited tier 1 of T: score <= 2 on top of the recipe's score <= 4"
    home.show("T1:L")
    assert preview(home)["label"].to_list() == ["second"], "the audited tier 1 of L: group C dropped by the recipe, 'first' by the audit step"
    home.show("DS:T")
    assert len(preview(home)) == 5, "and the file has all five rows"
