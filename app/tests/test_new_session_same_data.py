"""Two sessions on one recipe and one set of data (item 633): "Start a new session" makes an empty one, the earlier one stays, and every place that looks for a session says WHICH one it means.

What the design expects (each point is a test below):
- a new session on the same data is a second register with no audit step; the first one is byte-equal afterwards;
- a view chooses between them by the session id: going back and forth finds the one it is on, and a new one is never confused with the earlier one;
- after a restart (a new view and a new manager) both are on disk, none is opened, and the list asks; the data loaded from files that two sessions hold is listed too;
- each session's zip holds its own steps only; deleting one leaves the other;
- the Data Import dialog says that several sessions hold the data and names none of them.

The way HOME strings these together is checked in the browser (`test_new_session_same_data_browser.py`).

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_new_session_same_data.py -q
"""
from __future__ import annotations

import io
import zipfile
from pathlib import Path
from types import SimpleNamespace

import pytest
import yaml

from app.modules import data_import_session as dis
from app.modules import session_choice as sc
from app.modules import session_register as sr
from app.modules.session_data import session_intake
from app.modules.session_manager import DuplicateSessions, SessionManager, data_source_of, files_now, make_audit_step
from app.tests.test_session_choice import _s
from app.tests.test_template_notice import DEMO, _template, _tree, _view
from utils.table_keys import clear_data_analysis_recipe_cache


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _sync(view, manager) -> dict:
    """What HOME's sync does after a read: find the register of the view's session, or make one (always a new one while the user asked for a new session), and say the view is on it."""
    new = view.wants_new_session(DEMO)
    register = manager.ensure_register(DEMO, files_now(view, DEMO), copy=view.recipe_run(DEMO), source=data_source_of(view, DEMO), prefer=view.session_of(DEMO), new=new,
                                       intake=session_intake(view.session_files(DEMO)) or None)
    view.use_session(DEMO, register["session_id"])
    manager.follow_session_data(view, DEMO, register)
    view.set_recipe_run(DEMO, manager.run_of_session(register))
    if new:
        view.new_session_complete(DEMO)
    return register


def _steps(reason: str) -> list:
    return [make_audit_step("filter_row", {"column": "year", "op": "gt", "value": 1900, "dtype": "Int64"}, reason, place="T2:samples_with_era")]


def _newest_steps(manager, sid) -> list:
    register = manager.read_register(sid)
    saves = sorted((manager.folder_of(sid) / "audits").rglob("audit_*.json"))
    return [s["reason"] for s in __import__("json").loads(saves[-1].read_text())["audit_pipeline"]] if saves and register["audits"] else []


@pytest.fixture
def two(tmp_path):
    """Session A with one audit step, then "Start a new session" on the same data: B. The files of A are noted before B is made."""
    recipes = tmp_path / "recipes"
    _template(recipes)
    manager = SessionManager(tmp_path / "user")
    view = _view(recipes, manager)
    a = _sync(view, manager)["session_id"]
    manager.write_t3_ghost(a, _steps("first session"), {}, recipe_sha256=view.recipe_run(DEMO).sha256)
    before = _tree(manager.folder_of(a))
    view.set_session_files(DEMO, None)
    view.want_new_session(DEMO)
    from app.tests.listed_data import take_example
    take_example(view, DEMO)
    b = _sync(view, manager)["session_id"]
    return SimpleNamespace(tmp=tmp_path, recipes=recipes, manager=manager, view=view, a=a, b=b, a_before=before)


def test_a_new_session_on_the_same_data_is_a_second_empty_one_and_the_first_is_untouched(two):
    assert two.a != two.b
    regs = {r: two.manager.read_register(r) for r in (two.a, two.b)}
    assert sr.main_data_hash_of(regs[two.a]["main_data"]["files"]) == sr.main_data_hash_of(regs[two.b]["main_data"]["files"])
    assert regs[two.b]["audits"] == [] and _newest_steps(two.manager, two.b) == []
    assert two.manager.earlier_on_same_data == 1, "HOME says that the earlier session is still in the list"
    assert _tree(two.manager.folder_of(two.a)) == two.a_before
    assert not two.view.wants_new_session(DEMO)


def test_the_view_goes_back_and_forth_by_the_id_of_the_session(two):
    files = files_now(two.view, DEMO)
    for wanted in (two.a, two.b, two.a):
        two.view.use_session(DEMO, wanted)
        found = two.manager.find_session(DEMO, files, prefer=two.view.session_of(DEMO))
        assert found["session_id"] == wanted
    with pytest.raises(DuplicateSessions):
        two.manager.find_session(DEMO, files)      # no session said: nothing is chosen in silence


def test_while_a_new_session_is_asked_for_no_earlier_one_is_found(two):
    files = files_now(two.view, DEMO)
    two.view.want_new_session(DEMO)
    assert two.view.session_of(DEMO) is None and two.view.recipe_run(DEMO) is not None
    assert two.manager.find_session(DEMO, files, prefer=two.view.session_of(DEMO), only_prefer=True) is None


def test_after_a_restart_both_are_there_none_is_opened_and_the_list_asks(two):
    manager = SessionManager(two.tmp / "user")
    view = _view(two.recipes, manager)      # the data is loaded, no session is said
    assert view.session_of(DEMO) is None
    view.set_recipe_run(DEMO, None)
    assert sc.several_hold_the_data(manager, view, DEMO)
    rows, refused = sc.pending(manager, view, DEMO)
    assert {r.session_id for r in rows} == {two.a, two.b} and refused == 0
    assert "Several sessions were made on the data now loaded" in sc.intro_words("Start a new session", several=True)
    view.use_session(DEMO, two.b)
    assert not sc.several_hold_the_data(manager, view, DEMO) and sc.pending(manager, view, DEMO) == ([], 0)


def test_the_list_marks_which_sessions_are_on_the_loaded_data(two):
    """The list also holds sessions on other data, so the sentence may not say that all of them are on the loaded data. MUTATION: `loaded_data` never set -> fails."""
    manager = SessionManager(two.tmp / "user")
    view = _view(two.recipes, manager)
    view.set_recipe_run(DEMO, None)
    register = manager.read_register(two.a)
    mine = register["main_data"]["data_hash"]
    listed = [_s("s_mine", rid=DEMO), _s("s_other", rid=DEMO)]
    registers = {"s_mine": register, "s_other": {**register, "main_data": {**register["main_data"], "data_hash": "0" * 64}}}
    rows = {r.session_id: r for r in sc.rows_for(listed, registers, DEMO, "", loaded_hash=mine)[0]}
    assert rows["s_mine"].loaded_data and not rows["s_other"].loaded_data
    assert sc.LOADED_DATA_WORDS in sc.row_lines(rows["s_mine"]) and sc.LOADED_DATA_WORDS not in sc.row_lines(rows["s_other"])
    pending, _ = sc.pending(manager, view, DEMO)
    assert pending and all(r.loaded_data for r in pending)


def test_each_session_zip_holds_its_own_steps_only(two):
    two.manager.write_t3_ghost(two.b, _steps("second session"), {}, recipe_sha256=two.view.recipe_run(DEMO).sha256)
    for sid, own, other in ((two.a, "first session", "second session"), (two.b, "second session", "first session")):
        zf = zipfile.ZipFile(io.BytesIO(two.manager.export_session_zip(sid)))
        saves = "".join(zf.read(n).decode() for n in zf.namelist() if "/audits/" in n)
        assert own in saves and other not in saves


def test_deleting_one_session_leaves_the_other_and_the_view_forgets_the_deleted_one(two):
    assert two.view.session_of(DEMO) == two.b
    two.manager.delete_session(two.b)
    two.view.forget_runs_of([two.b])
    assert two.view.session_of(DEMO) is None
    assert two.manager.find_session(DEMO, files_now(_view(two.recipes, two.manager), DEMO))["session_id"] == two.a
    assert _tree(two.manager.folder_of(two.a)) == two.a_before


def test_looking_at_the_sessions_of_an_older_folder_rewrites_nothing(two):
    manager = SessionManager(two.tmp / "user")
    before = _tree(manager.root)
    view = _view(two.recipes, manager)
    view.set_recipe_run(DEMO, None)
    sc.pending(manager, view, DEMO)
    manager.list_all_sessions()
    after = _tree(manager.root)
    after.pop("index.json", None)      # the list of sessions keeps an index of what it read; no file of a session is written
    before.pop("index.json", None)
    assert after == before


def test_the_data_import_dialog_names_no_session_when_several_hold_the_data(two):
    registers = two.manager.read_register(two.a)
    files = {t: {"sha256": f["sha256"]} for t, f in registers["main_data"]["files"].items()}
    table = sorted(files)[0]
    current = {**files, table: {"sha256": "0" * 64}}      # the view reads another file for one table now
    upload = two.tmp / "upload.tsv"
    upload.write_text("x\n")
    verdict = SimpleNamespace(ok=True, tables=[table], tmp_path=upload, name="upload.tsv")
    impact = dis.import_impact(current, [verdict], {upload: files[table]["sha256"]}, recipe_id=DEMO, sessions_root=two.manager.root)
    assert impact.several == 2 and impact.reopens is None
    assert dis.dialog_title(impact) == "Several sessions already hold this data"
    assert any("opens none of them" in line for line in dis.dialog_lines(impact))


def test_a_template_that_was_left_is_on_no_session(tmp_path):
    """Back on a template, files loaded there are not quietly taken for the session the view was on before: with several on those data the app asks."""
    from app.modules.orchestrator import DataOrchestrator
    orch = DataOrchestrator(tmp_path)
    orch.use_session("left", "s_left")
    orch.use_session("chosen", "s_chosen")
    orch.forget_chosen(keep="chosen")
    assert orch.session_of("left") is None and orch.session_of("chosen") == "s_chosen"


# ── Where the app has no Session panel (task NEW-SESSION-PANEL-OFF) ──────────────────────────────────────────────────
_SETTINGS = sorted((Path(__file__).resolve().parents[2] / "config" / "app_features").glob("*.yaml"))


class _Flags(yaml.SafeLoader):
    """The flags of a settings file; the panel files it includes are not read."""


_Flags.add_constructor("!include", lambda loader, node: None)


def test_no_shipped_setup_without_the_session_panel_has_an_upload_or_the_audit():
    """So none of them shows the "Saved work is not loaded" or the Data Import ways to a second session on the same data."""
    off = {p.stem: f for p in _SETTINGS if not (f := yaml.load(p.read_text(encoding="utf-8"), Loader=_Flags)["flags"]).get("session_management_enabled")}
    assert set(off) == {"pipeline-static", "pipeline-exploration-simple", "web-demo", "demo-vetinst"}, sorted(off)
    for name, flags in off.items():
        assert not any(flags.get(k) for k in ("data_ingestion_enabled", "metadata_ingestion_enabled", "t3_sandbox_enabled")), name


def test_without_the_session_panel_two_sessions_on_the_same_data_are_told_and_none_is_opened_or_added(two):
    """The folder shared with a setup that has the panel: nothing is listed, nothing is chosen for the user (D-1058, D-1339)."""
    assert sc.pending(two.manager, two.view, DEMO, False) == ([], 0)
    files = files_now(two.view, DEMO)
    before = sorted(p.name for p in two.manager.root.iterdir())
    with pytest.raises(DuplicateSessions) as refused:
        two.manager.ensure_register(DEMO, files, copy=two.view.recipe_run(DEMO), prefer=None)
    told = str(refused.value)       # the sentence HOME shows the user (read in the code, the screen is not tested here)
    assert f"Several sessions of the template {DEMO} on this data are stored" in told and "The app does not choose between them." in told
    assert sorted(p.name for p in two.manager.root.iterdir()) == before
