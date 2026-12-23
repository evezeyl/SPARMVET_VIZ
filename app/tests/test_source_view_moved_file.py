"""
The Source view of HOME follows the file it reads when the copy moves.

The data of a first use is first a copy in the view's intake folder; when the session is made the mapping moves to the session's own copy
(`SessionManager.follow_session_data`) and the intake copy is removed. The Source table HOME keeps is a lazy read of a path, so the key it is
kept under holds that path: otherwise the preview reads the removed file and shows "No such file" until the page is reloaded.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_source_view_moved_file.py -q
"""
import hashlib
import shutil

import pytest

from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.session_data import SessionFile
from app.tests.home_harness import Home, ViewWorld, ids
from app.tests.test_home_view_choices import table


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def held(path) -> SessionFile:
    return SessionFile(path=path, rel=f"data/{path.name}", sha256=hashlib.sha256(path.read_bytes()).hexdigest(), original_name="T.tsv", origin="example")


def test_the_source_table_is_read_from_where_the_copy_is_now(tmp_path, monkeypatch):
    world = ViewWorld(tmp_path)
    intake, session = tmp_path / "intake", tmp_path / "session"
    intake.mkdir(), session.mkdir()
    first = intake / "T.tsv"
    shutil.copy(world.data_file, first)
    world.orch.set_session_files("tiny", {"T": held(first)})
    home = Home(world, monkeypatch, view="SRC", subtab="subtab_p_table")
    assert ids(table(home, "SRC", "p_table", "T")) == ["s1", "s2", "s3", "s4", "s5"]

    moved = session / "T.tsv"
    shutil.copy(first, moved)
    world.orch.set_session_files("tiny", {"T": held(moved)})        # the session is made: the same bytes, in the session's folder
    first.unlink()                                                    # and the intake copy is pruned

    assert ids(table(home, "SRC", "p_table", "T")) == ["s1", "s2", "s3", "s4", "s5"]
