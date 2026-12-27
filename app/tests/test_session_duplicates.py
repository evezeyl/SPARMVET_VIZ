"""W2: two sessions of one template on the same data, and a copy that cannot be used, as the user meets them (HOME's theater, the export, the session panel, the export's texts).

The state: the same template and the exact same main data files are held by more than one stored session (a session folder copied by hand, two tabs that raced, an older bug).
The app runs nothing in it and does not choose between the sessions (D-0999 point 3); it says plainly which sessions they are, so the user can tell them apart in the session panel
and delete the ones she does not need (D-0962). Review of task/flat-copy, B1 to B3 (2026-12-03).
"""
from __future__ import annotations

import datetime
import io
import json
import shutil
import zipfile
from types import SimpleNamespace

import pytest

from app.handlers.export_handlers import build_export_provenance
from app.handlers.recipe_gate_handlers import view_data_status
from app.modules import recipe_copy as rc
from app.modules.export_refusal import export_refusal
from app.modules.session_choice import CHOOSE_TEXT
from app.modules.session_manager import SessionManager, identical_sessions, files_now
from app.tests.test_session_flat_copy import DEMO, RAW, _boot, _fresh_cache, _template, _view  # noqa: F401  (_fresh_cache is an autouse fixture)

SECOND_ID = "s_20261128T100299_dddddd"


class Notes:
    def __init__(self):
        self.calls = []

    def __call__(self, message, **kwargs):
        self.calls.append((kwargs.get("type"), message))


@pytest.fixture
def two_sessions(tmp_path):
    """One session made through the app, and a second made by copying its folder under another id (a hand copy): the same template on the same data, twice."""
    recipes = tmp_path / "recipes"
    template = _template(recipes)
    manager = SessionManager(tmp_path / "user")
    view = _view(recipes, manager)
    first = manager.ensure_register(DEMO, files_now(view, DEMO), copy=view.recipe_run(DEMO))
    manager.set_session_label(first["session_id"], "Same label")
    src, dst = manager.root / first["session_id"], manager.root / SECOND_ID
    shutil.copytree(src, dst)
    second = json.loads((dst / "session.json").read_text())
    second["session_id"] = SECOND_ID
    second["created_at"] = "2026-12-03T09:15:42+01:00"       # the copy was made later, but on the same day and with the same label
    (dst / "session.json").write_text(json.dumps(second))
    stale = first["created_at"]
    again = _view(recipes, manager)       # a view with no run yet: it opens the session of the template and its data
    return SimpleNamespace(tmp=tmp_path, recipes=recipes, template=template, manager=manager, view=again, first=first, first_id=first["session_id"], second_id=SECOND_ID, created_first=stale)


# -- B1: the export refuses, it never crashes ---------------------------------------------------------------------------------

def test_the_export_keys_in_the_duplicate_state_raise_what_the_export_catches(two_sessions):
    with pytest.raises((ValueError, FileNotFoundError)) as raised:       # the two kinds `export_bundle_download` catches around the keys
        two_sessions.view.compute_data_analysis_recipe_keys(DEMO)
    assert isinstance(raised.value, rc.CopyError)


def test_the_export_in_the_duplicate_state_hands_over_not_created_with_both_sessions_and_the_right_remedy(two_sessions):
    try:
        two_sessions.view.compute_data_analysis_recipe_keys(DEMO)
    except (ValueError, FileNotFoundError) as error:
        caught = error
    notes = Notes()

    refusal = export_refusal(SimpleNamespace(rejected_data_analysis_recipes={}, is_enabled=lambda flag: True), DEMO, caught, notes)

    assert refusal is not None
    archive = zipfile.ZipFile(io.BytesIO(refusal))
    assert archive.namelist() == ["EXPORT_NOT_CREATED.txt"]
    text = archive.read("EXPORT_NOT_CREATED.txt").decode()
    assert "nothing was exported" in text
    assert two_sessions.first_id in text and two_sessions.second_id in text
    assert "Continue" in text and "Session panel" in text and "Delete" not in text      # D-1339: nobody is asked to delete one
    assert "Blueprint" not in text                      # the session's copy is never edited (D-0962); the remedy is not "fix the recipe"
    assert notes.calls and notes.calls[0][0] == "error" and "Blueprint" not in notes.calls[0][1]


# -- B2: an unusable copy: the remedy is a new session, never an edit of the copy -----------------------------------------------

def test_an_unusable_copy_is_refused_by_the_export_with_the_remedy_of_a_new_session(two_sessions, tmp_path):
    error = rc.CopyError("the session's copy of its template was changed outside the app and is no longer the one that was kept")
    notes = Notes()

    refusal = export_refusal(SimpleNamespace(rejected_data_analysis_recipes={}, is_enabled=lambda flag: True), DEMO, error, notes)

    text = zipfile.ZipFile(io.BytesIO(refusal)).read("EXPORT_NOT_CREATED.txt").decode()
    assert "changed outside the app" in text
    assert "Blueprint" not in text and "fix it" not in text.lower()
    assert "Delete" in text and "new session" in text.lower() and "template" in text
    assert "Blueprint" not in notes.calls[0][1]


def test_a_template_that_failed_the_gate_still_points_to_blueprint():
    """The case of the template on disk failing its checks keeps its own remedy (the template is the thing to fix there)."""
    record = {"problems": ["[ST02] unknown action 'zz'"], "contact": "lab@example.org"}
    refusal = export_refusal(SimpleNamespace(rejected_data_analysis_recipes={DEMO: record}, is_enabled=lambda flag: True), DEMO, None, Notes())
    assert "Blueprint" in zipfile.ZipFile(io.BytesIO(refusal)).read("EXPORT_NOT_CREATED.txt").decode()


# -- B3: HOME's theater says it, and the user can tell the two sessions apart ---------------------------------------------------

def test_homes_theater_asks_for_a_choice_and_the_line_names_each_session_apart(two_sessions):
    boot = _boot(two_sessions.template)
    boot.flags = {"session_management_enabled": True}      # a deployment with the list of sessions
    status = view_data_status(boot, two_sessions.view, DEMO)

    assert status.usable is False
    assert status.other[0] == CHOOSE_TEXT       # the page asks to choose; it does not say that something cannot be used
    pair = [f"Same label (id {two_sessions.first_id})", f"Same label (id {two_sessions.second_id})"]      # one label twice: the id tells them apart
    assert status.other[1] in {f"Identical (same recipe, data and audit steps): {a} and {b}." for a, b in (pair, pair[::-1])}
    with pytest.raises(rc.SeveralSessions) as told:
        two_sessions.view.recipe_file(DEMO)
    line = str(told.value)                      # the line the session panel shows (the sync tells it), and the list shows the sessions
    assert "Several sessions" in line
    assert two_sessions.first_id in line and two_sessions.second_id in line     # the id tells two sessions of one label and one day apart
    assert "2026-12-03 09:15:42" in line                                         # created, to the second
    assert line.count("\"Same label\" (session id") == 2
    assert "Continue the one you want" in line and "Session panel" in line and "Delete" not in line      # D-1339
    assert "Identical (same recipe, data and audit steps)" in line      # the app says they are identical


def test_nothing_is_built_in_the_duplicate_state(two_sessions):
    with pytest.raises(rc.CopyError):
        two_sessions.view.materialize_tier1(DEMO, "Quality_metrics", two_sessions.tmp / "tables" / "q.parquet")
    assert not (two_sessions.tmp / "tables").exists() or not list((two_sessions.tmp / "tables").glob("*.parquet"))


def test_the_session_panel_can_tell_which_cards_are_the_duplicates():
    sessions = [
        {"session_id": "s_a", "data_analysis_recipe_id": "r", "main_data_hash": "h1"},
        {"session_id": "s_b", "data_analysis_recipe_id": "r", "main_data_hash": "h1"},
        {"session_id": "s_c", "data_analysis_recipe_id": "r", "main_data_hash": "h2"},       # other data: another session, not a duplicate
        {"session_id": "s_d", "data_analysis_recipe_id": "other", "main_data_hash": "h1"},   # other template
        {"session_id": "s_e", "data_analysis_recipe_id": "r", "main_data_hash": "", "legacy_problem": "old"},
    ]
    assert identical_sessions(sessions) == {"s_a": ["s_b"], "s_b": ["s_a"]}
    assert identical_sessions(sessions[2:]) == {}


# -- the run file of the export: the export names the copy in the store, not a path that is deleted at the next start ------------

def test_the_export_names_the_copy_by_its_session_and_hash_not_by_a_path_of_this_machine(two_sessions):
    shutil.rmtree(two_sessions.manager.root / SECOND_ID)      # one session again: the view runs
    run = two_sessions.view.recipe_run(DEMO)
    assert run is not None
    prov = build_export_provenance(
        now=datetime.datetime(2026, 12, 3, 12, 0, 0), data_analysis_recipe_id=DEMO, safe_name="jdoe", app_features="qa", preset="web", dpi=300,
        all_plots=[], tiers_exported=["T1"], data_analysis_recipe_sha=run.sha256, data_sha="d" * 64,
        bootloader=SimpleNamespace(available_data_analysis_recipes={}), orchestrator=two_sessions.view)

    path_text = prov["data_analysis_recipe_path"]
    assert "recipe_copies" not in path_text and str(two_sessions.manager.root) not in path_text       # W4a: no run folder; a path of this machine is not a reference
    assert run.session_id and f"sessions/{run.session_id}/{DEMO}.yaml" in path_text, "the copy is the file named by the template id in the session folder (D-1034)"
    assert f"hash of the file, comments included: {run.file_sha256}" in path_text and "session's copy" in path_text
    assert f"hash of what the recipe says, comments not counted: {run.content_sha256}" in path_text
    assert prov["data_analysis_recipe_name"] == DEMO
