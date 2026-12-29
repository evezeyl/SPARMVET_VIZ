"""The export says at each figure whether the calculated values followed the audit steps (D-2045): the report and the text file beside the picture, the real download run headless.

The staged recipe (`plot_table_world`): 5 entities, groups A A B B B; here the named place `c_t2` counts the rows of each group (`n_group`) and the two figures show that count.
A step AT `c_t2` runs after the count: B still says 3 after one of its entities was removed. A step at the table runs before it.

# @deps
# consumes: app/handlers/export_handlers.py, app/tests/plot_table_world.py, app/tests/test_export_audited_tables.py (step), app/tests/audit_export_harness.py
# @end_deps
"""
import io
import zipfile
from types import SimpleNamespace

import pytest

from app.modules.orchestrator import DataOrchestrator
from app.modules.session_manager import make_audit_step
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.plot_table_world import Tier3World
from app.tests.test_export_audited_tables import step
from app.tests.test_calculated_cases import OVER_COUNTRY, case, write_case
from app.tests.test_export_download_path import _download_function, _run
from utils.table_keys import clear_data_analysis_recipe_cache

COUNT = {"action": "polars_with_columns", "named_exprs": {"n_group": "pl.len().over('group')"}}
NOT_FOLLOWED = "Calculated values in this figure did not follow your audit steps (n_group): they still count what was removed."
AFTER = "Calculated values in this figure"


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def bundle(root, monkeypatch, nodes):
    world = Tier3World(root, tier2=(COUNT,), tier3=None)
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    recipe.write_text(recipe.read_text().replace("mapping: {x: sample_id}", "mapping: {x: sample_id, y: n_group}").replace("mapping: {x: group}", "mapping: {x: group}")
                      .replace("          - name: plotnine_geom_bar\n            params: {}\n      p_plain", "          - name: plotnine_geom_point\n            params: {}\n      p_plain"))
    clear_data_analysis_recipe_cache()
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    [data] = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes)))
    archive = zipfile.ZipFile(io.BytesIO(data))
    assert "EXPORT_NOT_CREATED.txt" not in archive.namelist(), archive.namelist()
    return {n.split("/", 1)[-1]: archive.read(n) for n in archive.namelist()}


def said(members):
    """{plot id: the text of the notes file beside its picture} and the report."""
    notes = {n.rsplit("/", 1)[-1].removesuffix("_notes.txt"): members[n].decode() for n in members if n.endswith("_notes.txt")}
    return notes, members["report.qmd"].decode()


def test_a_step_after_the_count_is_told_in_the_report_and_beside_the_picture_of_the_figure_that_shows_it(tmp_path, monkeypatch):
    notes, report = said(bundle(tmp_path, monkeypatch, [step("T2:c_t2", op="ne", value=4)]))
    assert NOT_FOLLOWED in notes["p_steps"] and notes["p_steps"].count(AFTER) == 1
    assert AFTER not in notes["p_plain"], "it shows the group only: no calculated value of it differs"
    assert report.count("did not follow your audit steps") == 1


def test_a_step_before_the_count_followed_and_nothing_says_it_did_not(tmp_path, monkeypatch):
    notes, report = said(bundle(tmp_path, monkeypatch, [step("T1:T", op="ne", value=4)]))
    assert notes and all(AFTER not in text for text in notes.values())
    assert "did not follow" not in report and "cannot tell whether calculated" not in report


def test_no_row_step_runs_no_measure(tmp_path, monkeypatch):
    from app.modules import calculated_run
    monkeypatch.setattr(calculated_run, "measure", lambda *a, **k: pytest.fail("measured with no step"))
    notes, _ = said(bundle(tmp_path, monkeypatch, []))
    assert all(AFTER not in text for text in notes.values())


def test_a_measure_that_failed_altogether_is_told_as_cannot_tell(tmp_path, monkeypatch):
    from app.modules import calculated_run
    monkeypatch.setattr(calculated_run, "measure", lambda *a, **k: None)
    notes, _ = said(bundle(tmp_path, monkeypatch, [step("T2:c_t2", op="ne", value=4)]))
    assert "cannot tell whether calculated values in this figure followed your audit steps: the recipe could not be run" in notes["p_steps"]


def case_bundle(root, monkeypatch, spec, node):
    """The export of a case of `test_calculated_cases` with the audit step `node`."""
    write_case(root, spec)
    world = SimpleNamespace(root=root, data_analysis_recipes_dir=root, orch=DataOrchestrator(root))
    view = world.orch.compute_data_analysis_recipe_keys("r")
    [data] = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS, recipe_id="r", **audit_kwargs(world, [node])))
    archive = zipfile.ZipFile(io.BytesIO(data))
    assert "EXPORT_NOT_CREATED.txt" not in archive.namelist(), archive.namelist()
    return {n.split("/", 1)[-1]: archive.read(n) for n in archive.namelist()}


def test_an_entity_removed_at_one_table_and_counted_by_another_is_said_in_the_export(tmp_path, monkeypatch):
    """Nothing else in the bundle says it: the removal note is about rows that are left, and the figure holds no row of the entity."""
    spec = case([], {"p": ("J", {"x": "gene", "y": "n"}, None)}, meta_steps=[OVER_COUNTRY])
    node = make_audit_step("filter_row", {"column": "sample_id", "op": "ne", "value": "Ola", "na": "remove"}, reason="r", place="T1:hits", started_from="x")
    notes, report = said(case_bundle(tmp_path, monkeypatch, spec, node))
    line = ("Calculated values in this figure still count an entity you removed at one table (n). "
            "If you removed only its lines of that table, this can be right.")
    assert line in notes["p"] and report.count(line) == 1


DROPPED = "The app did not check values worked out from the columns your audit steps remove."


@pytest.mark.parametrize("join_steps, told", [([{"action": "polars_with_columns", "named_exprs": {"m": "pl.col('x').mean()"}}], True), ([], False)])
def test_a_dropped_column_the_recipe_worked_something_out_from_is_told_in_the_export(tmp_path, monkeypatch, join_steps, told):
    spec = case([], {"p": ("J", {"x": "gene", "y": "sample_id"}, None)}, join_steps=join_steps)
    node = make_audit_step("drop_column", {"column": "x"}, reason="r", place="T1:J", started_from="x")
    notes, report = said(case_bundle(tmp_path, monkeypatch, spec, node))
    assert (DROPPED in notes["p"]) is told and report.count(DROPPED) == int(told)
