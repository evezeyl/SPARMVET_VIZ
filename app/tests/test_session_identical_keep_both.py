"""D-1339: two identical sessions (the same recipe, main data and audit steps) that arise outside the import stay. No check at save; both are listed and each says it is the same as the
other; the app does not ask to delete one; a Restore of either opens that one and it STAYS the open one at the next sync; only the import still refuses a duplicate (D-1325).

MUTATIONS (each seen failing): M1 `find_session` ignores `prefer` -> the restored session does not stay open; M2 `_refuse_several` says "Delete" again -> the line tests fail;
M3 `identical_sessions` ignores the steps hash -> the list test fails.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_session_identical_keep_both.py -q
"""
import json
import shutil

import pytest

from app.modules import session_register as sr
from app.modules.session_manager import DuplicateSessions, files_now
from app.tests.register_seed import write_register
from app.tests.test_session_keys_missing_told import Home
from app.tests.test_session_errors_visible import Screen
from shiny import reactive

SECOND = "s_20261128T100299_dddddd"


def _identical_pair(home):
    """The first session made through the app, and a second one of the same template content on the same data (a folder copied by hand, two tabs that raced)."""
    home.sync()
    with reactive.isolate():
        first = home.home_state.get()["session_id"]
    src, dst = home.manager.root / first, home.manager.root / SECOND
    shutil.copytree(src, dst)      # a folder copied by hand: its own copy of the template, the same data, the same (no) steps
    second = json.loads((dst / sr.REGISTER_FILE).read_text())
    second["session_id"] = SECOND
    second["created_at"] = "2026-12-03T09:15:42+01:00"
    (dst / sr.REGISTER_FILE).write_text(json.dumps(second))
    return first, SECOND


def _state(home):
    with reactive.isolate():
        return home.home_state.get()


def test_the_message_names_both_says_they_are_identical_and_never_asks_to_delete(tmp_path, monkeypatch):
    home = Home(tmp_path, monkeypatch)
    first, second = _identical_pair(home)
    reg = home.manager.read_register(first)
    with pytest.raises(DuplicateSessions) as err:
        home.manager.find_session(reg["data_analysis_recipe_id"], reg["main_data"]["files"], sr.copy_content_of(reg))
    text = str(err.value)
    assert first in text and second in text
    assert "Identical (same recipe, data and audit steps)" in text
    assert "Continue the one you want" in text and "Delete" not in text and "delete" not in text


def test_a_restored_identical_session_stays_the_open_one_at_the_next_sync(tmp_path, monkeypatch):
    """MUTATION M1 fails here: with no `prefer` in `find_session` the sync raises before `ensure_register` and the Restore is undone."""
    home = Home(tmp_path, monkeypatch)
    first, second = _identical_pair(home)
    for chosen in (second, first, second):      # either one, and back
        run = home.manager.run_of_session(home.manager.read_register(chosen))
        home.orchestrator.set_recipe_run("tiny", run)
        home.orchestrator.use_session("tiny", chosen)      # what a Restore does: the view says which session it is on
        with reactive.isolate():
            home.home_state.set({**home.home_state.get(), "session_id": chosen})
        home.notes.clear()
        home.sync()
        assert _state(home)["session_id"] == chosen, home.notes
        assert [m for t, m in home.notes if t in ("error", "warning") and "Several sessions" in m] == [], home.notes
        assert len(home.manager.list_all_sessions()) == 2, "nothing was deleted or merged"


def test_save_makes_no_check_for_a_duplicate(tmp_path, monkeypatch):
    """Two saves of one session with the same steps, and a second session with the same steps, are all written: no check at save."""
    home = Home(tmp_path, monkeypatch)
    first, second = _identical_pair(home)
    from app.tests.register_seed import a_step
    step = a_step(reason="a")
    home.manager.write_t3_ghost(first, [step], {})
    home.manager.write_t3_ghost(second, [step], {})
    assert len(home.manager.list_t3_ghosts(first)) == 1 and len(home.manager.list_t3_ghosts(second)) == 1
    assert home.manager.steps_hash_of_session(home.manager.read_register(first)) == home.manager.steps_hash_of_session(home.manager.read_register(second))


def test_the_list_shows_both_and_each_says_it_is_the_same_as_the_other(tmp_path, monkeypatch):
    """MUTATION M3 fails here (and the cards of a pair with other steps carry no such line)."""
    screen = Screen(tmp_path, monkeypatch, {})
    write_register(screen.manager, SECOND, screen.files)
    text = str(screen.run("session_management_ui"))
    from app.tests.test_session_errors_visible import KEY
    assert f"session_restore_{KEY}" in text and f"session_restore_{SECOND}" in text.replace("session_restore_s_", "session_restore_s_")
    assert text.count("same recipe, data and audit steps. You can continue either one.") == 2
    assert f"id {SECOND}" in text and f"id {KEY}" in text
    assert "delete the ones you do not need" not in text.lower() and "none of them runs" not in text


def test_the_list_of_the_template_says_which_sessions_are_identical():
    """HOME's list of the sessions of a template (where the user picks one) says it too; a session with other steps carries no such line."""
    from app.modules import session_choice as sc
    base = {"data_analysis_recipe_id": "r", "main_data_hash": "h"}
    sessions = [{**base, "session_id": "s_a", "label": "A", "steps_hash": "x"}, {**base, "session_id": "s_b", "label": "B", "steps_hash": "x"},
                {**base, "session_id": "s_c", "label": "C", "steps_hash": "y"}]
    rows, _ = sc.rows_for(sessions, {}, "r", "")
    lines = {r.session_id: sc.row_lines(r) for r in rows}
    assert any("Same as session B (id s_b): same recipe, data and audit steps" in line for line in lines["s_a"])
    assert any("Same as session A (id s_a)" in line for line in lines["s_b"])
    assert not any("Same as" in line for line in lines["s_c"])
