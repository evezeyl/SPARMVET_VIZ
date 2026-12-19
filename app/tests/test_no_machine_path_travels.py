"""No file that travels holds a machine path (D-1460; FROM-EXPORT-FIX point 5).

What travels is an export bundle and a session zip. Neither may name a place on the computer that made it: not the folder of the project, not the home folder of the user, not the temporary
folder, not the folder of the app, not the folder of the world the test ran in. Every member of both zips is searched by its bytes. A path that a decision asks for (a data path in the example-data
file, D-1225) is not written in these files.

The recipe file is named in README.txt and report.qmd by its name only (or its path below the project when the recipe lies in it), never by its absolute path.

Mutation index (each seen failing): MUTATION P1 `session_register.describe_files` writes the raw path (`original_path`) instead of `portable_path(...)`; MUTATION P2 README.txt and report.qmd write
the absolute path of the recipe file again.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_no_machine_path_travels.py -q
"""
import io
import tempfile
import zipfile
from pathlib import Path

import pytest

from app.modules.session_part import build_temporary_session
from app.tests.audit_export_harness import FLAGS, audit_kwargs
from app.tests.test_export_audited_tables import _fresh_cache, step, world_of  # noqa: F401 (the fixture is used by name)
from app.tests.test_export_download_path import _download_function, _run

PROJECT = Path(__file__).resolve().parents[2]


def machine_paths(world):
    """The paths of this computer that no travelling file may hold: (what it is, the text)."""
    found = [("the project folder", str(PROJECT)), ("the home folder", str(Path.home())), ("the temporary folder", tempfile.gettempdir().rstrip("/") + "/"),
             ("the folder of the world of the test", str(world.root))]
    return [(what, text) for what, text in found if text and text != "/"]


def holds(members: dict, world):
    """`[(member, what, the line)]` for every member that holds a machine path (searched by bytes)."""
    hits = []
    for name, data in members.items():
        for what, text in machine_paths(world):
            at = data.find(text.encode("utf-8"))
            if at >= 0:
                line = data[max(0, data.rfind(b"\n", 0, at) + 1): data.find(b"\n", at) if data.find(b"\n", at) >= 0 else len(data)]
                hits.append((name, what, line[:200].decode("utf-8", "replace")))
    return hits


def exported_bundle(root, monkeypatch, nodes):
    world = world_of(root, False)
    view = world.orch.compute_data_analysis_recipe_keys("tiny")
    yielded = _run(_download_function(world, view, [], monkeypatch, flags=FLAGS, **audit_kwargs(world, nodes)))
    archive = zipfile.ZipFile(io.BytesIO(yielded[0]))
    assert "EXPORT_NOT_CREATED.txt" not in archive.namelist(), archive.namelist()
    return {n: archive.read(n) for n in archive.namelist()}, world


def test_no_file_of_an_export_bundle_holds_a_machine_path(tmp_path, monkeypatch):
    members, world = exported_bundle(tmp_path, monkeypatch, [step("T1:T", op="ne", value=4, reason="s4 failed")])
    assert any(n.endswith("README.txt") for n in members) and any(n.endswith("report.qmd") for n in members)
    assert any("/session/" in n for n in members), "the session part is searched too"
    assert not holds(members, world), '\n'.join(map(str, holds(members, world)))


def test_no_file_of_a_bundle_without_audit_steps_holds_a_machine_path(tmp_path, monkeypatch):
    members, world = exported_bundle(tmp_path, monkeypatch, [])
    assert not holds(members, world), '\n'.join(map(str, holds(members, world)))


def test_no_file_of_a_session_zip_holds_a_machine_path(tmp_path):
    world = world_of(tmp_path, False)
    scratch = tmp_path / "scratch"
    scratch.mkdir()
    manager, session_id = build_temporary_session(scratch, world.orch, "tiny", [step("T1:T", op="ne", value=4, reason="s4 failed")], {})
    archive = zipfile.ZipFile(io.BytesIO(manager.export_session_zip(session_id)))
    members = {n: archive.read(n) for n in archive.namelist()}
    assert len(members) > 3
    # the folder the session zip was made from is the scratch folder inside the world: it is a machine path too
    assert not holds(members, world), '\n'.join(map(str, holds(members, world)))


def test_the_search_can_fail(tmp_path):
    """The search finds a path in a file that holds one (so that an empty result means something)."""
    world = world_of(tmp_path, False)
    assert holds({"a.txt": f"path: {PROJECT}/x.yaml".encode()}, world)
    assert holds({"a.txt": f"path: {Path.home()}/x.yaml".encode()}, world)
    assert holds({"a.txt": b"path: x.yaml"}, world) == []


def test_a_recipe_file_is_named_without_its_absolute_path():
    from app.modules.session_register import recipe_file_words
    assert recipe_file_words(PROJECT / "testing" / "recipes" / "x.yaml", PROJECT) == "testing/recipes/x.yaml", "inside the project: the path from its root"
    assert recipe_file_words("/somewhere/else/tiny.yaml", PROJECT) == "tiny.yaml", "outside the project: the file name only"
    assert recipe_file_words("/somewhere/else/tiny.yaml", None) == "tiny.yaml"
    assert recipe_file_words("", PROJECT) == "n/a" and recipe_file_words(None, None) == "n/a"


def test_a_session_whose_table_was_read_at_its_usual_place_writes_no_machine_path(tmp_path):
    """The register of a session made with no intake (a table read where the recipe lists it): `describe_files` names the file the app read, an absolute path. It must not be written."""
    from app.modules import recipe_copy
    from app.modules.session_manager import SessionManager, data_source_of, files_now
    world = world_of(tmp_path, False)
    manager = SessionManager(tmp_path / "sessions_here")
    files = files_now(world.orch, "tiny")
    assert all(str(entry["path"]).startswith("/") for entry in files.values()), "the files read are absolute paths: the thing to hide"
    copy = recipe_copy.import_template(Path(world.orch.recipe_file("tiny")), "tiny")
    register = manager.ensure_register("tiny", files, copy=copy, source=data_source_of(world.orch, "tiny"), intake={})
    archive = zipfile.ZipFile(io.BytesIO(manager.export_session_zip(register["session_id"])))
    members = {n: archive.read(n) for n in archive.namelist()}
    assert not holds(members, world), "\n".join(map(str, holds(members, world)))
    assert any(b"original_path" in data for data in members.values()), "the record of the original path is there (as null)"
