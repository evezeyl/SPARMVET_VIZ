"""Controls that fit their setup, and the session list marks (items 593, 594, 595 of 2026-12-25).

Stated before the run (D-0561):
- 593: the simple exploration setup offers neither import of a finished result (no Session panel, so no report of an import either);
- 594: the list's button for a new session is there where data can be uploaded (its words as before), there with words that fit where data cannot be uploaded but the template has
  usable example data, and not there where neither is so; the sentence above the list promises the same;
- the example files change: a new session takes the new files, the old session keeps its own copy and gives the same result;
- 595: a session made from example data is marked when the files it copied differ from the files listed now, by content; never for an uploaded file.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_setup_controls.py -q
"""
from __future__ import annotations

from pathlib import Path

import pytest

from app.modules import example_data_use as edu
from app.modules import session_choice as sc
from app.modules import session_register as sr
from app.tests.test_example_data_session import DEMO, ROOT, TABLE, _fresh_cache, _rows, _sync, _view, world  # noqa: F401
from app.tests.test_import_switch import _flags_of as _flags
from utils.id_completion import METADATA_ID

SETUPS = ROOT / "config" / "app_features"


# -- 593 --------------------------------------------------------------------------------------------------------------

def test_the_simple_exploration_setup_offers_no_import_of_a_finished_result():
    flags = _flags("pipeline-exploration-simple")
    assert flags["bundle_import_enabled"] is False and flags["session_zip_import_enabled"] is False
    assert flags["export_enabled"] is True, "the export of a result stays"


def test_no_shipped_setup_offers_the_bundle_import_without_the_session_panel():
    for path in sorted(SETUPS.glob("*.yaml")):
        flags = _flags(path.stem)
        assert flags["session_management_enabled"] or not (flags["bundle_import_enabled"] and flags["export_enabled"]), path.stem


# -- 594: the button and the sentence above the list -----------------------------------------------------------------

@pytest.mark.parametrize("has_example, data_upload, words", [
    (True, True, "Start a new session with data I choose"),
    (False, True, "Start a new session with data I choose"),
    (True, False, "Start a new session"),
    (False, False, None),
])
def test_the_button_for_a_new_session_follows_what_it_can_do(has_example, data_upload, words):
    assert sc.new_session_words(has_example, data_upload) == words


def test_the_sentence_above_the_list_promises_what_the_buttons_do():
    assert sc.intro_words(sc.NEW_WORDS).endswith("or start a new one with data you choose.")
    assert sc.intro_words(sc.NEW_WORDS_NO_UPLOAD).endswith("or start a new one.")
    none = sc.intro_words(None)
    assert "Continue a session" in none and "start a new" not in none


def test_has_example_data_means_at_least_one_listed_file_that_is_there(world):
    view = _view(world)
    assert edu.has_example_data(view, DEMO)
    for entry in world.entries.values():
        (world.base / entry.from_project).unlink(missing_ok=True)
    assert not edu.has_example_data(view, DEMO), "a list whose files are all gone offers nothing"
    (world.recipes / f"{DEMO}.data.yaml").unlink()
    assert not edu.has_example_data(view, DEMO)


# -- the example files change ------------------------------------------------------------------------------------------

def _start(world):
    view = _view(world)
    edu.take_example_data(view, DEMO)
    return view, _sync(view, world.manager)


def _change(world, table=TABLE):
    """Add one data line to a listed file (a copy of its last line)."""
    path = world.base / world.entries[table].from_project
    text = path.read_text(encoding="utf-8").rstrip("\n")
    path.write_text(f"{text}\n{text.splitlines()[-1]}\n", encoding="utf-8")
    return path


def _mark(world, register, view) -> bool:
    return edu.made_on_earlier_example(register, view.example_data_of(DEMO))


def test_a_new_session_takes_the_changed_files_and_the_old_one_keeps_its_copy_and_result(world):
    first_view, first = _start(world)
    before = first_view.read_source(DEMO, TABLE).collect()
    _change(world)
    second_view, second = _start(world)
    assert second["session_id"] != first["session_id"], "other files are another session"
    assert _rows(second_view, TABLE) == before.height + 1, "the new session reads the new file"
    again = _view(world)                                  # the old session, restored: the view reads the copies it holds
    register = world.manager.read_register(first["session_id"])
    edu.follow_example_session(again, world.manager, DEMO, register)
    assert again.read_source(DEMO, TABLE).collect().equals(before), "the old session gives the same result as before"
    assert _mark(world, register, again) and not _mark(world, second, again)


# -- 595: the mark -----------------------------------------------------------------------------------------------------

def test_the_mark_is_by_content_and_goes_when_the_file_is_as_it_was(world):
    view, register = _start(world)
    path = world.base / world.entries[TABLE].from_project
    original = path.read_bytes()
    assert not _mark(world, register, view)
    path.write_bytes(original)                            # written again: another date, the same content
    assert not _mark(world, register, view)
    _change(world)
    assert _mark(world, register, view)
    path.write_bytes(original)
    assert not _mark(world, register, view), "changed back"


def test_one_of_several_files_is_enough_and_the_metadata_counts(world):
    view, register = _start(world)
    assert len({e.from_project for e in world.entries.values()}) > 1
    _change(world, METADATA_ID)
    assert _mark(world, register, view)


def test_a_listed_file_that_is_missing_marks_the_session(world):
    view, register = _start(world)
    (world.base / world.entries[TABLE].from_project).unlink()
    assert _mark(world, register, view)


def test_an_uploaded_file_is_never_compared_with_the_example_data(world):
    view, register = _start(world)
    for rec in register["main_data"]["files"].values():
        rec["source"] = "uploaded"
    for rec in register["metadata_versions"]:
        rec["source"] = "uploaded"
    _change(world)
    _change(world, METADATA_ID)
    assert not _mark(world, register, view)


def test_a_list_that_cannot_be_read_marks_nothing(world):
    view, register = _start(world)
    (world.recipes / f"{DEMO}.data.yaml").write_text(": not yaml :\n  - [", encoding="utf-8")
    assert not _mark(world, register, view), "what cannot be read cannot be said to differ"


def test_the_list_of_sessions_carries_the_mark_in_its_row(world):
    view, register = _start(world)
    later = _view(world)
    rows, _ = sc.pending(world.manager, later, DEMO)
    assert [r.older_example for r in rows] == [False]
    _change(world)
    rows, _ = sc.pending(world.manager, _view(world), DEMO)
    assert [r.older_example for r in rows] == [True] and not rows[0].older_template
    assert sc.row_lines(rows[0])[-1] == "Made with earlier example data."
    from app.handlers.session_list_handlers import list_ui
    html = str(list_ui(DEMO, rows, 0, sc.NEW_WORDS))
    assert 'style="font-weight: 600;">Made with earlier example data.</div>' in html, "the same place and look as the mark of an older template"


def test_a_new_session_on_unchanged_example_files_is_the_session_already_there(world):
    """One session per template and data (D-0999): the button's answer "Continue" opens it, it does not make a second one."""
    _, first = _start(world)
    _, again = _start(world)
    assert again["session_id"] == first["session_id"]
