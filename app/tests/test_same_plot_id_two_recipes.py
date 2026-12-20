"""Two recipes with the same table id and the same plot id: the export of each holds its own plot (D-0771, D-1168; task PLOT-ID-RULE-CONFLICT).

D-0771: a plot id is unique within its recipe and two recipes may use the same one; "test hazards - including functionning of recipe and recipe with audit steps - to ensure
that there cannot be any 'scientific reproducibility' problems (eg. no mixing)". D-1168: "each plot is still read from the correct recipe and correct table".

The engine part (the stored tables `<recipe id>@...`, the clean-up at opening, the audit copies and HOME's audited plot table) is held by
`app/tests/test_stored_files_per_recipe.py`. This file runs the REAL download generator headless (the harness of `test_export_download_path.py`) on two recipes of ONE
recipe folder, `tiny` and `other`, that write the same table `T`, the same join `C` and the same plot `p` (with a named tier 3 of its own, `p_t3`, so `C/T3_p_t3.tsv` is written),
on different data, sharing the one folder of stored tables of the app:

- the export of each holds its own plot table and names its own recipe, in turn and again (a stored file of the other recipe is never served);
- an audit step at the tier 3 of `p` in `tiny` changes `tiny`'s exported plot table only; the export of `other` in between holds `other`'s original rows, and `tiny`'s audited
  export is the same before and after it.

Mutation index (each seen failing): MUTATION S1 `tier3_path_for` leaves the recipe id out of the name (`app/shared/build.py`); MUTATION S2 the export reads the recipe `tiny`
whatever recipe is open (`recipe_choice` returns the default).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_same_plot_id_two_recipes.py -q
"""
import io
import zipfile
from pathlib import Path

import polars as pl
import pytest

from app.modules.session_manager import make_audit_step
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.test_cache_chain import World, bump
from app.tests.test_export_download_path import _download_function, _run
from utils.table_keys import clear_data_analysis_recipe_cache

KEEP_A = {"action": "modif_filter", "column": "group", "op": "eq", "value": "A", "na": "remove"}
DATA = {"tiny": "sample_id\tgroup\ns1\tA\ns2\tA\ns3\tB\n", "other": "sample_id\tgroup\no7\tA\no8\tB\no9\tA\no10\tA\n"}
OWN_ROWS = {"tiny": ["s1", "s2"], "other": ["o7", "o9", "o10"]}     # what the tier-3 step of `p` (group A) leaves of each recipe's own data


def recipe_text(recipe_id: str) -> str:
    return f"""id: {recipe_id}
info: {{ui_label: {recipe_id.title()}}}
data_engine: python-polars
plot_engine: python-plotnine
data_schemas:
  T:
    source: {{type: local_tsv}}
    null_values: []
    strip: false
    completion: {{marker: not_in_original_data, meaning: no result for this entity}}
    input_fields:
      sample_id: {{original_name: sample_id, type: Categorical, ui_label: Sample, is_entity_id: true}}
      group: {{original_name: group, type: Categorical, ui_label: Group}}
    tier1: {{steps: []}}
joins:
  C:
    from: [T]
    tier1: {{steps: []}}
    tier2:
      c_t2: {{ui_label: C second tier, from: C, steps: []}}
    tier3:
      p_t3: {{ui_label: Own steps of p, from: c_t2, steps: [{{action: modif_filter, column: group, op: eq, value: A, na: remove}}]}}
analysis_groups:
  g:
    ui_label: G
    plots:
      p:
        ui_label: P of {recipe_id}
        from: p_t3
        mapping: {{x: group}}
        layers:
          - name: plotnine_geom_bar
            params: {{}}
"""


class TwoRecipes(World):
    """`tiny` and `other` in one recipe folder: the same table T, join C and plot p, other data."""

    def write_data_analysis_recipe(self, **_ignored) -> None:
        for rid, text in DATA.items():
            data = self.data_dir / f"{rid}.tsv"
            data.write_text(text)
            entry = self.data_analysis_recipes_dir / f"{rid}.yaml"
            entry.write_text(recipe_text(rid))
            listing = self.data_analysis_recipes_dir / f"{rid}.data.yaml"
            listing.write_text(f"recipe_id: {rid}\ntables:\n  T: {{path: ../data/{data.name}}}\n")
            for f in (data, entry, listing):
                bump(f)


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def step_at_p(value="s1"):
    return make_audit_step("filter_row", {"column": "sample_id", "op": "ne", "value": value, "dtype": "Categorical", "na": "keep"},
                           reason="resequenced", place="T3:p_t3", started_from="subtab_p")


def export(world: TwoRecipes, monkeypatch, recipe_id: str, nodes=(), in_audit=True):
    """`{name inside the bundle folder: bytes}` of one real export of `recipe_id`."""
    view = world.orch.compute_data_analysis_recipe_keys(recipe_id)
    audit = audit_kwargs(world, list(nodes), in_audit=in_audit, recipe_id=recipe_id) if nodes else {}
    function = _download_function(world, view, [], monkeypatch, flags=FLAGS, recipe_id=recipe_id,
                                  extra_values={"data_analysis_recipe_id": recipe_id}, **audit)
    archive = zipfile.ZipFile(io.BytesIO(_run(function)[0]))
    assert "EXPORT_NOT_CREATED.txt" not in archive.namelist(), archive.namelist()
    return {n.split("/", 1)[-1]: archive.read(n) for n in archive.namelist()}


def plot_rows(members, audited=False) -> list:
    return pl.read_csv(io.BytesIO(members["C/T3_p_t3_audited.tsv" if audited else "C/T3_p_t3.tsv"]), separator="\t", infer_schema_length=0)["sample_id"].to_list()


def stored_names(world: TwoRecipes) -> list:
    return sorted(p.name for p in Path(world.root / "user").rglob("*.parquet"))


def test_the_export_of_each_recipe_holds_its_own_plot_table_in_turn_and_again(tmp_path, monkeypatch):
    world = TwoRecipes(tmp_path)
    for _ in range(2):
        for rid in ("tiny", "other"):
            members = export(world, monkeypatch, rid)
            assert plot_rows(members) == OWN_ROWS[rid], rid
            readme = members["README.txt"].decode()
            assert f"Data analysis recipe name    : {rid}\n" in readme and f"Data analysis recipe path    : {rid}.yaml" in readme, rid
            assert "C/plots/p.png" in members, "the figure of the plot is in the bundle"
    names = stored_names(world)
    assert any(n == "tiny@C__T3_p_t3.parquet" for n in names) and any(n == "other@C__T3_p_t3.parquet" for n in names), names


def test_an_audit_step_at_the_shared_plot_id_of_one_recipe_never_reaches_the_other(tmp_path, monkeypatch):
    world = TwoRecipes(tmp_path)
    audited_first = export(world, monkeypatch, "tiny", nodes=[step_at_p("s1")])
    assert plot_rows(audited_first, audited=True) == ["s2"] and plot_rows(audited_first) == OWN_ROWS["tiny"], "the step at T3:p_t3 of tiny removes s1 from tiny's plot table"
    other = export(world, monkeypatch, "other")
    assert plot_rows(other) == OWN_ROWS["other"], "the export of the other recipe holds its own original plot table"
    audited_again = export(world, monkeypatch, "tiny", nodes=[step_at_p("s1")])
    assert audited_again["C/T3_p_t3.tsv"] == audited_first["C/T3_p_t3.tsv"], "the export of the other recipe in between changed nothing of tiny's"
    assert plot_rows(export(world, monkeypatch, "tiny")) == OWN_ROWS["tiny"], "with no audit step tiny's plot table is its original again"
