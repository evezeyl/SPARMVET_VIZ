"""The guide of the recipe in an export (D-1634, D-1639, D-1660): the author's file, byte for byte, beside the audit steps; README.txt and the report name it and say what the app has to tell about it;
no line is added to it; nothing in it runs when the report is rendered.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_recipe_guide_export.py -q

# @deps
# provides: test:recipe_guide_export
# consumes: app/modules/recipe_guide_view.py, app/handlers/export_handlers.py, app/tests/test_session_part_writer.py (make_session, export, step), app/tests/test_export_unread_tables.py (Wide)
# consumed_by: CI
# doc: .claude/design/export_specification.md
# @end_deps
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from app.modules import recipe_guide_view as gv
from app.tests.test_export_unread_tables import Wide
from app.tests.test_session_part_writer import export, make_session, sha, step
from utils.recipe_guide import FIRST_SENTENCE, guide_name
from utils.table_keys import clear_data_analysis_recipe_cache

NAME = guide_name("tiny")
HOSTILE = ("Written for recipe version: {{< include /etc/hostname >}} `{python} open('x','w')` <script>alert(1)</script>\n\n"
           "```{python}\nopen('ran_by_the_guide.txt', 'w').write('x')\n```\n<img src=x onerror=alert(1)>\n").encode()


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _exported(tmp_path, monkeypatch, guide, later=None):
    world = Wide(tmp_path)
    beside = Path(world.orch.recipe_file("tiny")).with_name(NAME)
    if guide is not None:
        beside.write_bytes(guide)
    nodes = [step("T1:T")]
    manager, sid = make_session(world, nodes)
    if later is not None:
        beside.write_bytes(later)
    world.orch.set_recipe_run("tiny", manager.run_of_session(manager.read_register(sid)))
    members, _ = export(world, monkeypatch, nodes, manager, sid)
    return members, sid


def test_the_guide_of_the_session_is_in_the_bundle_byte_for_byte_and_is_named(tmp_path, monkeypatch):
    guide = f"Written for recipe version: 1\n\n{FIRST_SENTENCE}\n\n## A heading of its own\ntext\n".encode()
    members, sid = _exported(tmp_path, monkeypatch, guide, later=b"another text\n")
    assert members[NAME] == guide == members[f"session/{sid}/{NAME}"], "nothing is added, and it is the session's guide, not the one the recipe has now"
    assert "audit_steps.yaml" in members, "it is beside the audit steps"
    readme, report = members["README.txt"].decode(), members["report.qmd"].decode()
    assert f"  {NAME} — the guide of the recipe" in readme
    results = report.split("# Results", 1)[1].split("# Technical", 1)[0]
    assert f"`{NAME}`" in results and "not the audit steps" in results
    assert yaml.safe_load(members["effective_run.yaml"])["fingerprints"]["output_files"][NAME] == sha(guide)


def test_an_export_without_a_guide_says_so(tmp_path, monkeypatch):
    members, _ = _exported(tmp_path, monkeypatch, None)
    assert NAME not in members
    assert gv.NO_GUIDE in members["README.txt"].decode() and gv.NO_GUIDE in members["report.qmd"].decode()


def test_nothing_of_a_hostile_guide_reaches_the_report_as_code(tmp_path, monkeypatch):
    members, _ = _exported(tmp_path, monkeypatch, HOSTILE)
    assert members[NAME] == HOSTILE
    report = members["report.qmd"].decode()
    assert "written for version" in report, "the version line of the guide is told, so its words are in the report"
    for raw in ("{{< include", "`{python} open", "<script>", "```{python}\nopen", "ran_by_the_guide", "onerror"):
        assert raw not in report, raw


def test_the_guide_the_recipe_has_now_is_exported_for_a_session_that_holds_none_and_it_is_said(tmp_path, monkeypatch):
    members, sid = _exported(tmp_path, monkeypatch, None, later=b"a new guide\n")
    assert members[NAME] == b"a new guide\n" and f"session/{sid}/{NAME}" not in members
    assert gv.recipe_copy.CURRENT_GUIDE_NOTE in members["README.txt"].decode()


# -- a fault of the guide never stops an export; a fault of the machine is not hidden (RECIPE-GUIDE-FIXES M2) -----------------------------------------------------------------------------------------
def test_a_session_register_with_a_wrong_guide_record_exports_with_the_guide_and_says_so(tmp_path, monkeypatch):
    import dataclasses
    from app.modules import recipe_copy as rc
    world = Wide(tmp_path)
    beside = Path(world.orch.recipe_file("tiny")).with_name(NAME)
    beside.write_bytes(b"Written for recipe version: 1\n")
    nodes = [step("T1:T")]
    manager, sid = make_session(world, nodes)
    run = manager.run_of_session(manager.read_register(sid))
    world.orch.set_recipe_run("tiny", dataclasses.replace(run, record={**run.record, "guide": "a text"}))
    members, _ = export(world, monkeypatch, nodes, manager, sid)
    assert members[NAME] == b"Written for recipe version: 1\n"
    assert rc.UNREADABLE_RECORD_NOTE in members["README.txt"].decode() and rc.UNREADABLE_RECORD_NOTE in members["report.qmd"].decode()


def test_an_unforeseen_fault_of_the_guide_writes_the_export_without_it_and_says_so_with_the_reason(tmp_path, monkeypatch):
    def broken(*args, **kwargs):
        raise AttributeError("a guide fault nobody foresaw")
    monkeypatch.setattr(gv, "guide_view", broken)
    members, _ = _exported(tmp_path, monkeypatch, b"Written for recipe version: 1\n")
    assert NAME not in members and "audit_steps.yaml" in members and "effective_run.yaml" in members, "the export is complete, without the guide"
    for text in (members["README.txt"].decode(), members["report.qmd"].decode()):
        assert "could not be read for this export (a fault inside the app)" in text and "AttributeError" not in text and "The rest of the export is complete" in text


def test_a_fault_of_the_machine_while_the_guide_is_read_is_not_hidden(tmp_path, monkeypatch):
    def full(*args, **kwargs):
        raise MemoryError()
    monkeypatch.setattr(gv, "guide_view", full)
    members, yielded = _exported(tmp_path, monkeypatch, b"Written for recipe version: 1\n")
    assert NAME not in members and "audit_steps.yaml" not in members, "no half export that looks complete"
    assert "ran out of memory" in " ".join(m.decode(errors="replace") for m in members.values())


# -- the import of an export bundle that holds `<id>_readme.md` (RECIPE-GUIDE-FIXES S6) ----------------------------------------------------------------------------------------------------------
def test_importing_a_bundle_gives_the_session_the_guide_of_its_session_part_and_a_root_file_changed_by_hand_is_refused_by_name(tmp_path, monkeypatch):
    """What HOME shows after an import: the guide the session was made with, from the session part of the bundle (`session/<id>/`), with no note. The copy at the root of the bundle is covered by the
    fingerprints of `effective_run.yaml` like every file of the export: one changed by hand makes the import refuse, naming the file, and nothing is written (the import never reads a guide as a guide
    of its own, which is text from somebody else)."""
    import io
    import zipfile
    from app.modules import recipe_copy as rc
    from app.modules.session_import import import_zip
    from app.modules.session_manager import SessionImportLimits, SessionImportRefused, SessionManager
    world = Wide(tmp_path)
    beside = Path(world.orch.recipe_file("tiny")).with_name(NAME)
    own = b"Written for recipe version: 1\n\nthe session's own guide\n"
    beside.write_bytes(own)
    nodes = [step("T1:T")]
    manager, sid = make_session(world, nodes)
    members, yielded = export(world, monkeypatch, nodes, manager, sid)
    assert members[NAME] == own == members[f"session/{sid}/{NAME}"]
    limits = SessionImportLimits(max_zip_bytes=10**8, max_unpacked_bytes=10**9, where="the test")
    source = zipfile.ZipFile(io.BytesIO(yielded[0]))
    root_name = next(n for n in source.namelist() if n.endswith("/" + NAME) and "/session/" not in n)
    changed = io.BytesIO()
    with zipfile.ZipFile(changed, "w") as out:
        for info in source.infolist():
            out.writestr(info.filename, b"an invented guide at the root" if info.filename == root_name else source.read(info.filename))
    refused = SessionManager(tmp_path / "refused")
    with pytest.raises(SessionImportRefused, match=f"{NAME} of this export does not match its fingerprint"):
        import_zip(refused, changed.getvalue(), limits=limits, expect="bundle")
    assert not list((tmp_path / "refused").rglob("*.json")), "nothing was written"
    other = SessionManager(tmp_path / "elsewhere")
    key = import_zip(other, yielded[0], limits=limits, expect="bundle")
    assert (other.folder_of(key) / NAME).read_bytes() == own, "the session holds the guide of its session part"
    beside.write_bytes(b"the recipe has another guide now\n")
    shown = rc.guide_for(world.orch, "tiny", other.run_of_session(other.read_register(key)))
    assert shown.guide.data == own and shown.note == "", "HOME shows the session's guide and says nothing about another"
