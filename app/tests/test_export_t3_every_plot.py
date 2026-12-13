"""D-1269: `<table>/T3_data_<plot>.tsv` is written for EVERY plot, and D-1285: the README says how to open a table in Excel.

The real download generator is run headless (as `test_export_audited_tables.py` runs it) on a recipe with three plots:
- `p` reads the join C, which has no tier-2 step: no step reaches it, its file holds the raw table (T1);
- `q` reads the join E, which has a tier-2 step: no step of its own, its file holds the Result (T2);
- `r` reads C and writes a tier-3 step of its own: its file holds the table after that step.
A plot with an audit step is covered by `test_export_audited_tables.py`.

What is proved:
- every plot has its file, and the file equals the table HOME draws that plot from (`materialize_tier3`, the orchestrator the plot uses);
- README.txt and report.qmd name, for each file, which table it is (T1, T2, or after the plot's own steps);
- the README holds the sentence that opens an exported table in Excel as UTF-8, and says there is no byte-order mark, and the tables really carry none.

Mutation index (each seen failing): MUTATION E1 the loop skips a plot that is not in `t3_table_plots` (p and q lose their file); MUTATION E2 `t3_file_sentence` answers "T2" for every plot
(the README names the wrong tier for p); MUTATION E3 `EXCEL_UTF8_LINES` removed from the README.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_t3_every_plot.py -q
"""
import io
import zipfile

import polars as pl
import pytest

from app.modules.app_root import app_folder
from app.handlers.export_handlers import EXCEL_UTF8_LINES
from app.tests.audit_export_harness import FLAGS
from app.tests.listed_data import copy_listing  # noqa: F401  (kept with the harness imports of the sibling tests)
from app.tests.test_export_download_path import _download_function, _run
from app.tests.test_export_unread_tables import Wide, _source
from app.tests.listed_data import list_data
from utils.table_keys import clear_data_analysis_recipe_cache
from app.tests.test_cache_chain import bump


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


class ThreePlots(Wide):
    """Sources T, U, V; joins C (no tier 2) and E (tier 2); plots p (C), q (E) and r (C with a tier-3 step)."""

    def write_data_analysis_recipe(self, **_ignored) -> None:
        for name, text in {"U": "sample_id\tweight\nu1\t1.5\nu2\t2.5\nu3\t3.5\n", "V": "sample_id\tcolor\nv1\tred\nv2\tblue\n"}.items():
            (self.data_dir / f"{name}.tsv").write_text(text)
        entry = self.data_analysis_recipes_dir / "tiny.yaml"

        keep_v = '{action: modif_filter, column: color, op: eq, value: red, na: remove}'
        keep_b = '{action: modif_filter, column: group, op: eq, value: B, na: remove}'
        plot = "        mapping: {x: group}\n        layers:\n          - name: geom_bar\n            params: {}\n"
        entry.write_text(("""id: tiny
info: {ui_label: Tiny}
data_engine: python-polars
plot_engine: python-plotnine
data_schemas:
""" + _source("T", "group") + _source("U", "weight", "Float64") + _source("V", "color") + f"""joins:
  C:
    ingredients:
      - dataset_id: T
    tier1: {{steps: []}}
  E:
    ingredients:
      - dataset_id: V
    tier1: {{steps: []}}
    tier2: {{steps: [{keep_v}]}}
analysis_groups:
  g:
    ui_label: G
    plots:
      p:
        ui_label: P
        target_dataset: C
{plot}      q:
        ui_label: Q
        target_dataset: E
{plot}      r:
        ui_label: R
        target_dataset: C
        tier3: {{steps: [{keep_b}]}}
{plot}""").replace("DATA/", str(self.data_dir) + "/"))
        list_data(entry, base=self.data_dir)
        bump(entry)


def _bundle(root, monkeypatch):
    world = ThreePlots(root)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS))
    archive = zipfile.ZipFile(io.BytesIO(yielded[0]))
    assert "EXPORT_NOT_CREATED.txt" not in archive.namelist(), archive.namelist()
    return {n.split("/", 1)[-1]: archive.read(n) for n in archive.namelist()}, world, view


def _tsv(members, name):
    return pl.read_csv(io.BytesIO(members[name]), separator="\t", infer_schema_length=0)


def _home_table(world, view, plot):
    """The table HOME draws the plot from: the orchestrator's own read, as `home_theater` reads it."""
    return world.orch.materialize_tier3(data_analysis_recipe_id="tiny", plot_id=plot, anchors_dir=app_folder(world.root / "user", "tables"), keys=view).collect()


def test_every_plot_has_its_t3_file_and_it_equals_the_table_home_draws_the_plot_from(tmp_path, monkeypatch):
    members, world, view = _bundle(tmp_path, monkeypatch)
    for plot, folder in (("p", "C"), ("q", "E"), ("r", "C")):
        name = f"{folder}/T3_data_{plot}.tsv"
        assert name in members, (name, sorted(members))
        home = _home_table(world, view, plot)
        exported = _tsv(members, name)
        assert exported.columns == home.columns, plot
        assert exported.height == home.height, plot
        assert exported["sample_id"].to_list() == home["sample_id"].cast(pl.String).to_list(), plot
    assert sorted(n for n in members if "T3_data_" in n and n.endswith(".tsv")) == ["C/T3_data_p.tsv", "C/T3_data_r.tsv", "E/T3_data_q.tsv"]


def test_a_plot_with_no_step_holds_the_table_it_reads_and_a_plot_with_a_step_holds_the_table_after_it(tmp_path, monkeypatch):
    members, _, _ = _bundle(tmp_path, monkeypatch)
    assert members["C/T3_data_p.tsv"] == members["C/T1_data.tsv"], "p reads C, which has no tier-2 step: its file is the raw table"
    assert members["E/T3_data_q.tsv"] == members["E/T2_data.tsv"], "q reads E, which has tier 2: its file is the Result"
    assert set(_tsv(members, "C/T3_data_r.tsv")["group"]) == {"B"} and set(_tsv(members, "C/T1_data.tsv")["group"]) > {"B"}, "r holds the table after its own step"


def test_readme_and_report_say_which_table_each_t3_file_is(tmp_path, monkeypatch):
    members, _, _ = _bundle(tmp_path, monkeypatch)
    readme = members["README.txt"].decode().splitlines()
    sentence = {plot: next(l for l in readme if f"T3_data_{plot}.tsv:" in l) for plot in ("p", "q", "r")}
    assert "raw table (T1" in sentence["p"] and "no tier-3 step and no audit step reaches this plot" in sentence["p"]
    assert "the Result (T2" in sentence["q"] and "no tier-3 step and no audit step reaches this plot" in sentence["q"]
    assert "after its own steps of the recipe" in sentence["r"]
    assert "one file for EVERY plot" in "\n".join(readme)
    report = members["report.qmd"].decode()
    for plot in ("p", "q", "r"):
        assert f"T3_data_{plot}.tsv" in report, plot
    assert "Data the plot reads (T1, unchanged)" in report and "Data the plot reads (T2, unchanged)" in report


def test_the_readme_says_how_to_open_a_table_in_excel_as_utf8_and_the_tables_carry_no_bom(tmp_path, monkeypatch):
    members, _, _ = _bundle(tmp_path, monkeypatch)
    readme = members["README.txt"].decode()
    text = " ".join(readme.split())
    assert "Data, From Text/CSV" in text and "File origin to UTF-8" in text and "no byte-order mark" in text
    for line in EXCEL_UTF8_LINES:
        assert line in readme
    for name, data in members.items():
        if name.endswith(".tsv"):
            assert not data.startswith(b"\xef\xbb\xbf"), name


def _audit_bundle(root, monkeypatch, nodes):
    from app.tests.audit_export_harness import audit_kwargs
    world = ThreePlots(root)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes, in_audit=True)))
    archive = zipfile.ZipFile(io.BytesIO(yielded[0]))
    assert "EXPORT_NOT_CREATED.txt" not in archive.namelist(), archive.namelist()
    return {n.split("/", 1)[-1]: archive.read(n) for n in archive.namelist()}, world, view


def test_in_audit_mode_a_plot_beside_the_audited_place_holds_the_original_table_and_the_plot_downstream_the_audited_one(tmp_path, monkeypatch):
    """The step is written at T1 of T: p and r (read C, built from T) are downstream; q (reads E, built from V) is beside it."""
    from app.modules.session_manager import make_audit_step
    node = make_audit_step("filter_row", {"column": "group", "op": "eq", "value": "A", "dtype": "Categorical", "na": "remove"}, reason="keep group A", place="T1:T", started_from="subtab_p")
    members, world, view = _audit_bundle(tmp_path, monkeypatch, [node])
    downstream = _tsv(members, "C/T3_data_p.tsv")
    assert set(downstream["group"]) == {"A"} and downstream.height < _tsv(members, "C/T1_data.tsv").height, "the plot downstream holds the audited table"
    assert members["E/T3_data_q.tsv"] == members["E/T2_data.tsv"], "the plot beside the place holds the original table it reads"
    assert _tsv(members, "E/T3_data_q.tsv")["sample_id"].to_list() == _home_table(world, view, "q")["sample_id"].cast(pl.String).to_list()
    readme = members["README.txt"].decode().splitlines()
    assert "after the audit steps" in next(l for l in readme if "C/T3_data_p.tsv:" in l)
    beside = next(l for l in readme if "E/T3_data_q.tsv:" in l)
    assert "after the audit steps" not in beside and "no audit step reaches this plot" in beside


def test_the_export_has_no_access_to_exploration_filters_so_no_t3_file_can_hold_one(tmp_path, monkeypatch):
    """D-0327, D-0005: exploration filters (`applied_filters`) are never exported. The export takes no such input and its T3 files do not depend on the screen:
    the same bundle files come out for two different screens. The browser test `test_export_download.py` (a filter applied in HOME, then an export from each view)
    covers the real HOME wiring."""
    import inspect
    from app.handlers import export_handlers
    assert "applied_filters" not in inspect.signature(export_handlers.define_export_server).parameters
    first, _, _ = _bundle(tmp_path / "a", monkeypatch)
    second_world = ThreePlots(tmp_path / "b")
    view = second_world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(second_world, view, [], monkeypatch, flags=FLAGS, screen_view=lambda: "Audit mode, data view T1"))
    second = {n.split("/", 1)[-1]: zipfile.ZipFile(io.BytesIO(yielded[0])).read(n) for n in zipfile.ZipFile(io.BytesIO(yielded[0])).namelist()}
    for name in ("C/T3_data_p.tsv", "C/T3_data_r.tsv", "E/T3_data_q.tsv"):
        assert first[name] == second[name], name
