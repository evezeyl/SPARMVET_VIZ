"""The export never writes two members of one name (FROM-EXPORT-FIX point 4).

A recipe that reached the export without the place-name check (F09 refuses `_audited` in a place id) wrote `C/T2_c_t2_audited.tsv` twice: the audited table of `c_t2` and the original table of a place
called `c_t2_audited`. Now the export is refused with ONE plain line that names both places, before anything is written; and the zip writer, the one place where members are added, refuses a
second member of one name whatever wrote it.

Mutation index (each seen failing): MUTATION Q1 the writer does not check the name (the unit test fails); MUTATION Q2 the check before the write is left out (the line does not name both places: the writer's
refusal names only the file).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_member_collision.py -q
"""
import io
import zipfile

import pytest

from app.handlers.export_handlers import FingerprintedZip
from app.modules import export_places as ep
from app.modules.export_fault import ZipMemberCollision
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.plot_table_world import KEEP_FROM_2
from app.tests.test_export_audited_tables import _fresh_cache, step, world_of  # noqa: F401 (the fixture is used by name)
from app.tests.test_export_download_path import _download_function, _run
from utils.recipe_graph import build_graph
from utils.table_keys import clear_data_analysis_recipe_cache, load_data_analysis_recipe


def _world_with_a_lookalike(root):
    world = world_of(root, False)
    recipe = world.data_analysis_recipes_dir / "tiny.yaml"
    text = recipe.read_text()
    marker = "    tier2:\n      c_t2: "
    assert marker in text
    lookalike = '    tier2:\n      c_t2_audited: {ui_label: Look-alike, from: C, steps: [{action: modif_filter, column: score, op: ge, value: 1, na: remove}]}\n      c_t2: '
    recipe.write_text(text.replace(marker, lookalike, 1))
    clear_data_analysis_recipe_cache()
    return world


def _export(world, monkeypatch, nodes, notes):
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    return _run(_download_function(world, view, notes, monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes)))


def test_two_places_that_would_write_one_file_refuse_the_export_and_name_both(tmp_path, monkeypatch):
    world = _world_with_a_lookalike(tmp_path)
    notes = []
    yielded = _export(world, monkeypatch, [step("T2:c_t2", op="ne", value=4, reason="s4 failed")], notes)
    assert len(yielded) == 1
    archive = zipfile.ZipFile(io.BytesIO(yielded[0]))
    assert archive.namelist() == ["EXPORT_NOT_CREATED.txt"], "no zip with a shadowed table"
    text = archive.read("EXPORT_NOT_CREATED.txt").decode()
    assert "T2_c_t2_audited.tsv" in text
    assert "the audited table of the place T2:c_t2" in text and "the table of the place T2:c_t2_audited" in text, "both places are named"
    assert "Suggestion:" in text
    assert [m for t, m in notes if t == "error" and "same name" in m]


def test_the_same_recipe_without_an_audit_step_is_exported(tmp_path, monkeypatch):
    world = _world_with_a_lookalike(tmp_path)
    archive = zipfile.ZipFile(io.BytesIO(_export(world, monkeypatch, [], [])[0]))
    names = archive.namelist()
    assert "EXPORT_NOT_CREATED.txt" not in names
    assert len([n for n in names if n.endswith("T2_c_t2_audited.tsv")]) == 1, "one file of that name: the look-alike's own table"


def test_the_zip_writer_refuses_a_second_member_of_one_name():
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, mode="w") as archive:
        zf = FingerprintedZip(archive)
        zf.writestr("a/x.tsv", "one")
        with pytest.raises(ZipMemberCollision) as raised:
            zf.writestr("a/x.tsv", "two")
        assert "a/x.tsv" in raised.value.text
        zf.writestr("a/y.tsv", "other")
    assert sorted(zipfile.ZipFile(io.BytesIO(buffer.getvalue())).namelist()) == ["a/x.tsv", "a/y.tsv"]


def test_planned_members_and_collisions_of_a_graph(tmp_path):
    world = _world_with_a_lookalike(tmp_path)
    raw = load_data_analysis_recipe(world.data_analysis_recipes_dir / "tiny.yaml").raw
    graph = build_graph(raw)
    assert ep.colliding_members(graph, lambda table: table) == {}, "no audit: every file has its own name"
    members = [m for m, _ in ep.planned_members(graph, lambda table: table)]
    assert len(members) == len(set(members))
