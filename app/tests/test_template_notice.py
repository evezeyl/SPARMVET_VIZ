"""The template changed: the notice, "Keep my copy" and "Start a new session on the new template" (slice W7 of `.claude/design/session_workspace.md`; D-0954, D-0958, D-0979, D-0999, D-1028).

What the design expects (each point is a test below):
- the notice appears only when the content hash of the template flattened NOW differs from the session's copy (D-0979): an unchanged template and a comment-only edit say nothing;
- the notice names the template, the day its files were last written and the top-level parts that differ;
- "Keep my copy" writes ONE event and changes nothing else of the register, the copy, or the rows the view shows; the notice does not come back until the template changes again, and it does after a
  second edit; choosing it twice adds no second event;
- the question before "Start a new session" is read only: the register and the session folder are byte-equal before and after it (the headless side of "Cancel changes nothing"; the click on Cancel
  is in the browser test); it names the audit steps and where they are written;
- YES (Eve, 2026-12-06, option a; replaces D-1028): the old session is NOT deleted (byte-equal, listed, restorable on its own copy); the view runs the template as it is now with no steps and no data; a template
  that fails its gate, or a view that is on another session, refuses with nothing changed; such a template offers only "Keep my copy";
- a template that cannot be read at all gets the notice with Keep only, and Keep hides it;
- NO DATA IS CARRIED OVER (Eve, 2026-12-06, D-1057, D-1058): the uploads of the old session stay in the old session and are not read by the new one; the user chooses the data; another session's folder is not touched.

Mutation index (each was made once and the named test failed):
  M1 `check` returns a notice when the content hashes are equal                         -> test_the_notice_appears_only_when_the_content_hashes_differ
  M2 `keep_my_copy` also bumps the copy's record / writes a second field                 -> test_keep_my_copy_writes_one_event_and_changes_nothing_else
  M3 `kept_key` is ignored (the notice always comes back)                                 -> test_keep_hides_the_notice_until_the_template_changes_again
  M4 `kept_key` compares nothing (the notice never comes back after a second edit)       -> test_keep_hides_the_notice_until_the_template_changes_again
  M5 `new_session_question` deletes (or touches) the session                              -> test_the_question_is_read_only_and_names_the_steps
  M6 `start_new_session` deletes the old session                                         -> test_yes_leaves_the_old_session_untouched_and_the_new_one_runs_the_template_as_it_is_now
  M7 `start_new_session` does not forget the run (the view keeps running the old copy)    -> test_yes_leaves_the_old_session_untouched_and_the_new_one_runs_the_template_as_it_is_now
  M8 `start_new_session` does not check the gate                                          -> test_a_template_that_fails_its_gate_offers_only_keep_and_refuses_a_new_session
  M9 `can_start_new` is always True                                                       -> test_a_template_that_fails_its_gate_offers_only_keep_and_refuses_a_new_session

  M10 `start_new_session` carries an upload of the old session over to the new one (D-1057)      -> test_a_main_data_upload_is_not_carried_to_the_new_session, test_a_metadata_upload_is_not_carried_to_the_new_session
  M11 the deletion also removes the same-hash copies of another session                        -> test_an_upload_shared_with_another_session_stays
  M13 `view_data_status` ignores the pending notice                                        -> test_a_changed_template_is_not_usable_until_the_answer
  M12 the question does not say the new session starts with no data                           -> test_the_question_says_the_new_session_starts_with_no_data

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_template_notice.py -q
"""
from __future__ import annotations

import hashlib
import os
from copy import deepcopy
from dataclasses import replace
import re
import shutil
from datetime import datetime, timedelta
from pathlib import Path
from types import SimpleNamespace

import pytest

from app.modules import session_data
from app.modules import recipe_copy as rc
from app.modules import session_register as sr
from app.modules import template_notice as tn
from utils.table_keys import clear_data_analysis_recipe_cache
from app.modules.orchestrator import DataOrchestrator
from app.tests.listed_data import copy_template, take_example
from app.modules.session_data import session_intake
from app.modules.session_manager import SessionManager, data_source_of, files_now
from app.src.bootloader import bootloader

ROOT = Path(__file__).resolve().parents[2]
RECIPES = ROOT / "testing" / "recipes"
RAW = ROOT / "testing" / "data"
DEMO = "1_test_data_ST22_dummy"
TABLE = "Quality_metrics"
TABLE_NAME = "T1: Quality metrics"
HITS_NAME = 'T3: Antimicrobial resistance genes, one cell per sample and gene (for the heatmap) (of ResFinder_genes)'


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _template(folder: Path) -> Path:
    return copy_template(RECIPES, folder, DEMO)


def _edit_template(path: Path, n: int = 3) -> None:
    """Another version of the template: the table `Quality_metrics` keeps only its first `n` rows (calling it again changes `n`)."""
    text = path.read_text(encoding="utf-8")
    start = text.index(f"  {TABLE}:")
    match = re.compile(r"    tier1: \{steps: \[(?:\{action: polars_head, n: \d+\})?\]\}").search(text, start)
    path.write_text(text[:match.start()] + f"    tier1: {{steps: [{{action: polars_head, n: {n}}}]}}" + text[match.end():], encoding="utf-8")
    clear_data_analysis_recipe_cache()


def _passes(_path: str) -> list:
    return []


def _view(recipes: Path, manager: SessionManager) -> DataOrchestrator:
    """A view of HOME on the example data of the template ("Continue", W4b; W5: the recipe names no data file)."""
    view = DataOrchestrator(recipes, copy_opener=rc.CopyOpener(manager), intake_dir=manager.new_intake_dir(), example_base=ROOT)
    take_example(view, DEMO)
    return view


def _sync(view: DataOrchestrator, manager: SessionManager) -> dict:
    """What HOME's sync does after the first read: the register of this data is found or made with the view's copy (the copies the view reads go into the session's folder), the view then
    reads the session's own copies and runs THAT session's copy of the template (`follow_session_data`, `_follow_session_copy`)."""
    register = manager.ensure_register(DEMO, files_now(view, DEMO), copy=view.recipe_run(DEMO), source=data_source_of(view, DEMO),
                                       intake=session_intake(view.session_files(DEMO)) or None)      # as HOME's sync: the copies the view reads are recorded
    manager.follow_session_data(view, DEMO, register)
    view.set_recipe_run(DEMO, manager.run_of_session(register))
    return register


@pytest.fixture
def world(tmp_path):
    recipes = tmp_path / "recipes"
    template = _template(recipes)
    manager = SessionManager(tmp_path / "user")
    view = _view(recipes, manager)
    register = _sync(view, manager)
    return SimpleNamespace(tmp=tmp_path, recipes=recipes, template=template, manager=manager, view=view, register=register, sid=register["session_id"])


def _notice(world, gate=_passes):
    run = world.view.recipe_run(DEMO)
    return tn.check(run, world.template, world.manager.read_register(world.sid), gate)


def _tree(folder: Path) -> dict:
    """Every file under `folder` with the hash of its bytes: two equal trees are byte-equal sessions."""
    return {str(p.relative_to(folder)): hashlib.sha256(p.read_bytes()).hexdigest() for p in sorted(folder.rglob("*")) if p.is_file()}


# -- the notice appears only when the content hashes differ (D-0979) ------------------------------------------------------------

def test_the_notice_appears_only_when_the_content_hashes_differ(world):
    assert _notice(world) is None, "the template was not touched: nothing is said"
    world.template.write_text("# a comment that changes no content\n" + world.template.read_text(encoding="utf-8"), encoding="utf-8")
    clear_data_analysis_recipe_cache()
    assert _notice(world) is None, "a comment is not a change of the flat template: the content hash is the check"       # MUTATION M1 fails here
    _edit_template(world.template)
    notice = _notice(world)
    assert notice is not None and notice.session_id == world.sid and notice.recipe_id == DEMO
    assert notice.copy_content_sha256 == world.view.recipe_run(DEMO).content_sha256
    assert notice.template_key == rc.import_template(world.template, DEMO).content_sha256 != notice.copy_content_sha256
    assert notice.can_start_new and not notice.problems


def test_no_notice_without_a_session_or_a_run(world):
    assert tn.check(None, world.template, None, _passes) is None
    run = world.view.recipe_run(DEMO)
    assert tn.check(SimpleNamespace(**{**run.__dict__, "session_id": ""}), world.template, None, _passes) is None


def test_the_notice_names_the_template_the_day_and_the_parts_that_differ(world):
    _edit_template(world.template)
    old = (datetime.now() - timedelta(days=3)).timestamp()
    os.utime(world.template, (old, old))
    for extra in (world.recipes / DEMO).rglob("*"):
        if extra.is_file():
            os.utime(extra, (old, old))
    notice = _notice(world)
    assert notice.changed_on == datetime.fromtimestamp(old).astimezone().isoformat(timespec="seconds")[:10], "the day is the modification time of the template's files"
    assert notice.parts and all(isinstance(k, str) and isinstance(w, str) for k, w in notice.parts)
    keys = [k for k, _ in notice.parts]
    assert "joins" in keys or "data_schemas" in keys, keys      # the edit is in one table's tier 1
    lines = tn.notice_lines(notice, sessions_offered=True)
    assert notice.label in lines[0] and notice.changed_on in lines[0]
    assert any(line.startswith("Parts that differ: ") for line in lines)
    assert any("Keep my copy" in line and "Start a new session" in line for line in lines)
    # D-1705: the sentence holds the words only; the internal keys are in the fold ("Internal names")
    parts_line = next(line for line in lines if line.startswith("Parts that differ: "))
    assert all(f"({k})" not in parts_line and k not in parts_line.replace(w, "") for k, w in notice.parts if k != w), parts_line
    internal = tn.internal_names(notice)
    assert internal and all(f"{w}: {k}" in internal for k, w in notice.parts if k != w), internal
    assert tn.internal_names(replace(notice, parts=(("same", "same"),))) == [], "a part whose words are its key has nothing to fold"
    assert tn.internal_names(replace(notice, parts=())) == []
    assert tn.differing_parts({"a": 1, "b": 2}, {"a": 1, "b": 3, "c": 4}) == [("b", "b"), ("c", "c")]
    assert tn.differing_parts({"a": 1, "z": 1}, {"a": 1}) == [("z", "z")], "a part only the copy has also differs"


# -- headings and sentences of steps (item 579, item 649): words only are not said as a change of a table -----------------------

def _head_step(path: Path, n: int | str, heading: str, sentence: str = "Why.") -> None:
    """The table `Quality_metrics` keeps its first `n` rows, in a step with this heading and sentence."""
    text = path.read_text(encoding="utf-8")
    start = text.index(f"  {TABLE}:")
    match = re.compile(r"    tier1: \{steps: \[[^\n]*\]\}").search(text, start)
    step = f"{{action: polars_head, n: {n}, ui_label: {heading}, description: {sentence}}}"
    path.write_text(text[:match.start()] + f"    tier1: {{steps: [{step}]}}" + text[match.end():], encoding="utf-8")
    clear_data_analysis_recipe_cache()


@pytest.fixture
def headed_world(tmp_path):
    """`world`, but the session's own copy already holds a step with a heading."""
    recipes = tmp_path / "recipes"
    template = _template(recipes)
    _head_step(template, 3, "Keep three")
    manager = SessionManager(tmp_path / "user")
    view = _view(recipes, manager)
    register = _sync(view, manager)
    return SimpleNamespace(tmp=tmp_path, recipes=recipes, template=template, manager=manager, view=view, register=register, sid=register["session_id"])


@pytest.mark.parametrize("heading,sentence", [("Keep a few", "Why."), ("Keep three", "Another why.")])
def test_when_only_a_heading_or_sentence_changed_no_data_table_is_said_to_differ(headed_world, heading, sentence):
    _head_step(headed_world.template, 3, heading, sentence)
    notice = _notice(headed_world)
    assert notice.parts == () and notice.texts_changed and notice.can_start_new
    said = " ".join(tn.notice_lines(notice, sessions_offered=True))
    assert "Only headings or sentences of recipe steps, or explanations of columns, differ: no table and no figure changes." in said, said
    assert "Parts that differ" not in said and "data tables" not in said and "written differently" not in said, said
    assert "'Keep my copy' keeps the old words" in said and "shows the new ones" in said, said
    assert tn.internal_names(notice) == []


def test_when_a_step_and_its_heading_changed_both_are_said(headed_world):
    _head_step(headed_world.template, 2, "Keep two")
    notice = _notice(headed_world)
    assert [k for k, _ in notice.parts] == ["data_schemas"] and notice.texts_changed
    said = " ".join(tn.notice_lines(notice, sessions_offered=True))
    assert "Parts that differ: the data tables." in said and "Headings or sentences of recipe steps, or explanations of columns, changed too." in said, said
    assert "no table and no figure changes" not in said


def test_when_no_heading_or_sentence_changed_the_notice_says_nothing_of_them(headed_world):
    _head_step(headed_world.template, 2, "Keep three")
    notice = _notice(headed_world)
    assert notice.parts and not notice.texts_changed
    assert "eading" not in " ".join(tn.notice_lines(notice, sessions_offered=True))


# -- "only headings or sentences differ" is said only of recipes that are otherwise written the same (order and kind of value) ---

_BARE = {"data_schemas": {"t": {"input_fields": {"a": "String", "b": "Int64"}, "tier1": {"steps": [{"action": "polars_head", "n": 1}, {"action": "polars_with_columns", "named_exprs": {"x": "1", "y": "2"}}]}}},
         "analysis_groups": {"g": {"plots": {"p1": {}, "p2": {}}}}}


def _swapped(mapping: dict) -> dict:
    return dict(reversed(list(mapping.items())))


def _changed(kind: str) -> dict:
    raw = deepcopy(_BARE)
    table, groups = raw["data_schemas"]["t"], raw["analysis_groups"]["g"]
    steps = table["tier1"]["steps"]
    if kind == "true":
        steps[0]["n"] = True
    elif kind == "float":
        steps[0]["n"] = 1.0
    elif kind == "input_fields":
        table["input_fields"] = _swapped(table["input_fields"])
    elif kind == "named_exprs":
        steps[1]["named_exprs"] = _swapped(steps[1]["named_exprs"])
    elif kind == "plots":
        groups["plots"] = _swapped(groups["plots"])
    steps[0]["ui_label"] = "A new heading"
    return raw


@pytest.mark.parametrize("kind", ["true", "float", "input_fields", "named_exprs", "plots"])
def test_words_only_is_false_when_something_else_is_written_differently(kind):
    assert not tn.words_only(_BARE, _changed(kind))


def test_words_only_is_true_for_a_heading_alone():
    assert tn.words_only(_BARE, _changed("nothing else"))


def test_a_number_written_as_another_kind_with_a_new_heading_is_not_said_to_change_nothing(headed_world):
    _head_step(headed_world.template, "3.0", "Keep a few")
    notice = _notice(headed_world)
    said = " ".join(tn.notice_lines(notice, sessions_offered=True))
    assert notice.texts_changed and "no table and no figure changes" not in said, said
    assert "so a table or a figure can differ" in said, said

# -- Keep my copy ---------------------------------------------------------------------------------------------------------------

def test_keep_my_copy_writes_one_event_and_changes_nothing_else(world):
    _edit_template(world.template)
    before = world.manager.read_register(world.sid)
    copy_file = sr.copy_record(before)["copy_path"]
    copy_bytes = (world.manager.folder_of(world.sid) / copy_file).read_bytes()
    rows_before = world.view.materialize_tier1(DEMO, TABLE, world.tmp / "tables" / f"{DEMO}@{TABLE}.parquet").collect()
    event = tn.keep_my_copy(world.manager, _notice(world))
    after = world.manager.read_register(world.sid)
    assert event is not None and after["events"][-1] == event and event["kind"] == sr.EVENT_TEMPLATE_KEPT
    assert after["events"][:-1] == before["events"] and len(after["events"]) == len(before["events"]) + 1
    changed = {k for k in set(before) | set(after) if before.get(k) != after.get(k)}
    # `last_used` has a resolution of one second (utils.timestamps.now_iso): the write may fall in the same second as the one before, so it may be equal; it never goes back
    assert changed in ({"events", "revision"}, {"events", "revision", "last_used"}), f"Keep changes the event list only (and the revision and time of every write): {changed}"        # MUTATION M2 fails here
    assert after["last_used"] >= before["last_used"]
    assert (world.manager.folder_of(world.sid) / copy_file).read_bytes() == copy_bytes, "the session's copy is untouched"
    clear_data_analysis_recipe_cache()
    again = world.view.materialize_tier1(DEMO, TABLE, world.tmp / "tables" / f"{DEMO}@{TABLE}.parquet").collect()
    assert again.equals(rows_before) and again.height > 3, "no table row changes: the view still runs the copy, not the edited template"


def test_keep_hides_the_notice_until_the_template_changes_again(world):
    _edit_template(world.template)
    first = _notice(world)
    tn.keep_my_copy(world.manager, first)
    assert tn.kept_key(world.manager.read_register(world.sid)) == first.template_key
    assert _notice(world) is None, "kept: not asked again"                                                          # MUTATION M3 fails here
    assert tn.keep_my_copy(world.manager, first) is None, "choosing it twice adds no second event"
    assert [e["kind"] for e in world.manager.read_register(world.sid)["events"]].count(sr.EVENT_TEMPLATE_KEPT) == 1
    _edit_template(world.template, n=5)
    second = _notice(world)
    assert second is not None and second.template_key != first.template_key, "a second edit of the template brings the notice back"        # MUTATION M4 fails here
    tn.keep_my_copy(world.manager, second)
    assert _notice(world) is None


def test_keep_does_nothing_when_the_sessions_folder_cannot_be_written(world, tmp_path):
    _edit_template(world.template)
    notice = _notice(world)
    read_only = SimpleNamespace(writable=False)
    assert tn.keep_my_copy(read_only, notice) is None


# -- Start a new session --------------------------------------------------------------------------------------------------------

def _steps(sm: SessionManager, sid: str) -> None:
    nodes = [{"id": f"n{i}", "node_type": "filter_row", "place": place, "params": {"column": "x", "op": "eq", "value": 1}, "reason": "test", "active": True}
             for i, place in enumerate(["T1:Quality_metrics", "T1:Quality_metrics", "T3:hits_no_hit_labelled"])]      # the last is the named T3 that the plot amr_heatmap reads
    sm.write_t3_ghost(sid, nodes, {}, recipe_sha256=sm.read_register(sid)["recipe_copy"]["sha256"])


def test_the_question_is_read_only_and_names_the_steps(world):
    _edit_template(world.template)
    empty = tn.new_session_question(world.manager, world.sid)
    assert empty.steps == 0 and "no audit step" in " ".join(tn.question_lines(empty, sessions_offered=True))
    _steps(world.manager, world.sid)
    folder = world.manager.root / world.sid
    tree_before, register_bytes = _tree(folder), (folder / sr.REGISTER_FILE).read_bytes()
    question = tn.new_session_question(world.manager, world.sid)
    assert (question.steps, dict(question.where)) == (3, {TABLE_NAME: 2, HITS_NAME: 1})      # the names come from the session's own copy (D-1766)
    text = " ".join(tn.question_lines(question, sessions_offered=True))
    assert "3 audit steps" in text and f"2 at {TABLE_NAME}" in text and f"1 at {HITS_NAME}" in text
    assert folder.is_dir() and (folder / sr.REGISTER_FILE).read_bytes() == register_bytes and _tree(folder) == tree_before, "asking changes nothing (the Cancel case)"     # MUTATION M5 fails here


def test_the_question_of_the_screen_names_the_places_while_the_recipe_waits_for_the_answer(world, monkeypatch):
    """The real click: the recipe of the view is empty while the question is open, so the names must come from the session's own copy. MUTATION: `_own_recipe` returns {} -> ids."""
    from shiny import reactive, ui

    from app.handlers import session_handlers
    _edit_template(world.template)
    _steps(world.manager, world.sid)
    functions, shown = {}, []
    monkeypatch.setattr(reactive, "Effect", lambda fn: functions.setdefault(fn.__name__, fn))
    monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
    monkeypatch.setattr(session_handlers.render, "ui", lambda fn=None, **k: fn if fn else (lambda f: f))
    monkeypatch.setattr(session_handlers.render, "download", lambda *a, **k: (lambda fn: fn))
    monkeypatch.setattr(ui, "notification_show", lambda message, **kw: shown.append(str(message)))
    monkeypatch.setattr(ui, "modal_show", lambda modal, **kw: shown.append(str(modal)))
    monkeypatch.setattr(session_handlers, "bootloader", SimpleNamespace(is_enabled=lambda flag: True, get_default_data_analysis_recipe=lambda: DEMO))
    pressed = {tn.NEW_SESSION_BUTTON: 1, "data_analysis_recipe_id": DEMO}

    class Input:      # the handlers' decorators name their inputs when they are made
        def __getattr__(self, name):
            return lambda: None
    session_handlers.define_session_server(Input(), lambda fn=None, **k: fn, SimpleNamespace(), session_manager=world.manager, current_app_features=None,
                                           home_state=reactive.Value({}), chosen_recipe=lambda: pressed.get("data_analysis_recipe_id") or DEMO, safe_input=lambda inp, key, default: pressed.get(key, default), orchestrator=world.view,
                                           recipe_raw=lambda: {})
    with reactive.isolate():
        functions["_ask_new_session_on_template"]()
    text = "".join(shown).replace("&quot;", '"')
    assert f"2 at {TABLE_NAME}" in text and f"1 at {HITS_NAME}" in text and "T1:Quality_metrics" not in text, text


def test_a_copy_that_cannot_be_read_leaves_the_places_named_by_their_ids(world):
    _edit_template(world.template)
    _steps(world.manager, world.sid)
    (world.manager.root / world.sid / f"{DEMO}.yaml").write_text("changed outside the app", encoding="utf-8")
    question = tn.new_session_question(world.manager, world.sid)
    assert dict(question.where) == {"T1:Quality_metrics": 2, "T3:hits_no_hit_labelled": 1}


def test_yes_leaves_the_old_session_untouched_and_the_new_one_runs_the_template_as_it_is_now(world):
    """Eve, 2026-12-06 (option a, replacing D-1028): the old session is NOT deleted; the view leaves it and runs the template as it is now, on data the user chooses."""
    _steps(world.manager, world.sid)
    old_folder = world.manager.root / world.sid
    old_copy = world.view.recipe_run(DEMO).content_sha256
    _edit_template(world.template)
    tree = _tree(old_folder)
    started = tn.start_new_session(world.manager, world.view, world.sid, DEMO, world.template, _passes)
    assert _tree(old_folder) == tree, "the old session is byte-equal: register, saves, copy of the old template, data"                 # MUTATION M6 fails here
    assert [s["session_id"] for s in world.manager.list_all_sessions()] == [world.sid], "it stays in the session list"
    assert started.removed is None
    now = rc.import_template(world.template, DEMO)
    assert started.run.content_sha256 == now.content_sha256 != old_copy and started.run.session_id == "", "the view runs the template as it is now (fresh copy, no session yet)"      # MUTATION M7 fails here
    assert world.view.session_files(DEMO) == {}, "the data of the old session is not carried over: the user chooses it"
    # the user chooses OTHER data (the upload of one table): a NEW session on the template as it is now
    world.view.set_session_files(DEMO, {TABLE: _upload_main(world)[TABLE]})
    new = _sync(world.view, world.manager)
    assert new["session_id"] != world.sid and sr.copy_record(new)["content_sha256"] == now.content_sha256
    saves, _ = world.manager.scan_t3_ghosts(new["session_id"])
    assert saves == [] and tn.new_session_question(world.manager, new["session_id"]).steps == 0, "no audit steps in the new session"
    assert tn.check(world.view.recipe_run(DEMO), world.template, world.manager.read_register(new["session_id"]), _passes) is None, "no notice for the new session"
    assert _tree(old_folder) == tree, "still untouched"


def test_restoring_the_old_session_runs_its_own_copy_and_the_notice_does_not_push_it_to_the_new_template(world):
    _steps(world.manager, world.sid)
    old_copy = world.view.recipe_run(DEMO).content_sha256
    _edit_template(world.template)
    tn.start_new_session(world.manager, world.view, world.sid, DEMO, world.template, _passes)
    # Restore of the old session: the view runs ITS copy (what `session_handlers` sets) on its own data
    register = world.manager.read_register(world.sid)
    run = world.manager.run_of_session(register)
    take_example(world.view, DEMO)      # a Restore also sets the files of the session the view reads (here: the example data it was made on)
    world.view.set_recipe_run(DEMO, run)
    assert run.content_sha256 == old_copy != rc.import_template(world.template, DEMO).content_sha256, "the old copy, not the changed template"
    saves, _ = world.manager.scan_t3_ghosts(world.sid)
    assert len(saves[0]["audit_pipeline"]) == 3, "its audit steps are still there"
    assert not _home_status(world).usable, "the template is still different: the notice comes first, nothing is drawn from the new template"
    tn.keep_my_copy(world.manager, _notice(world))
    assert _home_status(world).usable and world.view.recipe_run(DEMO).content_sha256 == old_copy, "Keep: the old session goes on with its own copy"


def test_yes_refuses_when_the_view_is_on_another_session(world):
    _edit_template(world.template)
    tree = _tree(world.manager.root / world.sid)
    with pytest.raises(tn.NewSessionRefused, match="no longer on that session"):
        tn.start_new_session(world.manager, world.view, "s_20200101T000000_abcdef", DEMO, world.template, _passes)
    assert _tree(world.manager.root / world.sid) == tree


# -- a template that fails its gate, or cannot be read ---------------------------------------------------------------------------

def test_a_template_that_fails_its_gate_offers_only_keep_and_refuses_a_new_session(world):
    text = world.template.read_text(encoding="utf-8")
    world.template.write_text(text.replace("analysis_groups:", "analysis_groupz:", 1), encoding="utf-8")
    clear_data_analysis_recipe_cache()
    notice = _notice(world, gate=bootloader.copy_gate)
    assert notice is not None and notice.problems and not notice.can_start_new                                          # MUTATION M9 fails here
    lines = " ".join(tn.notice_lines(notice, sessions_offered=True))
    assert "no longer passes its checks" in lines and "analysis_groups" in lines
    tree = _tree(world.manager.root / world.sid)
    with pytest.raises(tn.NewSessionRefused, match="no longer passes its checks"):                                      # MUTATION M8 fails here
        tn.start_new_session(world.manager, world.view, world.sid, DEMO, world.template, bootloader.copy_gate)
    assert _tree(world.manager.root / world.sid) == tree, "nothing changed"
    tn.keep_my_copy(world.manager, notice)
    assert _notice(world, gate=bootloader.copy_gate) is None, "Keep hides it"


def test_a_template_that_cannot_be_read_gets_the_notice_with_keep_only(world):
    world.template.write_text("id: [this is not a recipe\n", encoding="utf-8")
    clear_data_analysis_recipe_cache()
    notice = _notice(world)
    assert notice is not None and not notice.can_start_new and notice.template_key.startswith("gate:") and notice.parts == ()
    assert "cannot be read" in " ".join(notice.problems)
    tn.keep_my_copy(world.manager, notice)
    assert _notice(world) is None
    world.template.write_text("id: [still not a recipe, in another way\n", encoding="utf-8")
    clear_data_analysis_recipe_cache()
    again = _notice(world)
    assert again is not None, "another reason it cannot be read: the notice comes back"
    assert again.template_key != notice.template_key


def test_a_gate_that_raises_refuses_the_template(world):
    _edit_template(world.template)

    def _boom(_path):
        raise RuntimeError("the checker broke")
    notice = _notice(world, gate=_boom)
    assert notice is not None and not notice.can_start_new and "the checker broke" in notice.problems[0]


# -- the new session carries no data (Eve, 2026-12-06, D-1057, D-1058) ---------------------------------------------------

def _upload_main(world) -> dict:
    """The per-session mapping of an upload that changes one main table (`Quality_metrics` with its first 10 data lines), kept as Data Import keeps it (the view's intake folder)."""
    source = RAW / DEMO / "test_data_Quality_metrics_20260307_105756.tsv"
    lines = source.read_text(encoding="utf-8").splitlines(keepends=True)
    up = world.tmp / "upload" / "Quality_metrics_small.tsv"
    up.parent.mkdir(parents=True, exist_ok=True)
    up.write_text("".join(lines[:11]), encoding="utf-8")
    stored, _ = session_data.put(world.view.intake_dir, up, up.name, ".tsv")
    return {TABLE: stored}


def _upload_metadata(world) -> dict:
    """The per-session mapping of an uploaded metadata file (the recipe's own file as bytes: Data Import keeps the copy after its check)."""
    from utils.table_keys import load_data_analysis_recipe
    own = world.view.locate_dataset_file(DEMO, "metadata_schema", load_data_analysis_recipe(world.view.recipe_file(DEMO)).raw["metadata_schema"])
    up = world.tmp / "upload" / "metadata_mine.tsv"
    up.parent.mkdir(parents=True, exist_ok=True)
    up.write_bytes(own.read_bytes())
    stored, _ = session_data.put(world.view.intake_dir, up, up.name, ".tsv")
    return {"metadata_schema": stored}


def _on_upload(world, mapping: dict) -> dict:
    """A session whose view read an upload: the view's mapping set, the register made as HOME's sync makes it. Replaces the world's own session."""
    shutil.rmtree(world.manager.root / world.sid)
    world.view.set_session_files(DEMO, None)
    take_example(world.view, DEMO)      # the other tables: the example data of the template, copied again (W5: the recipe names no data file)
    held = world.view.session_files(DEMO)
    if "metadata_schema" in mapping:    # as Data Import does: every table that reads the metadata file (the same bytes, D-0969, D-1018) reads the upload
        mapping = {**mapping, **{t: mapping["metadata_schema"] for t, f in held.items() if t != "metadata_schema" and f.sha256 == held["metadata_schema"].sha256}}
    world.view.set_session_files(DEMO, {**held, **mapping})
    register = _sync(world.view, world.manager)
    assert world.view.recipe_run(DEMO).session_id == register["session_id"]
    return register


def _start(world) -> tn.NewSession:
    _edit_template(world.template)
    return tn.start_new_session(world.manager, world.view, world.view.recipe_run(DEMO).session_id, DEMO, world.template, _passes)


def test_a_main_data_upload_is_not_carried_to_the_new_session(world):
    """Eve, 2026-12-06 (D-1057, D-1058): the new session runs on data the user chooses, never the earlier data."""
    mapping = _upload_main(world)
    old = _on_upload(world, mapping)
    old_folder = world.manager.folder_of(old["session_id"])
    assert world.view.session_files(DEMO)[TABLE].path == old_folder / mapping[TABLE].rel, "the view reads the session's own copy"
    started = _start(world)
    assert old_folder.is_dir() and (old_folder / mapping[TABLE].rel).is_file(), "the old session stays, with its folder and its data copies"
    assert world.view.session_files(DEMO) == {}, "the view reads no file of the old session: the user chooses the data"      # MUTATION M10 fails here
    assert DEMO in started.data_changed
    assert world.view.locate_dataset_file(DEMO, TABLE, {}) is None, "a table with no file waits (D-0764); nothing is read in its place"
    assert [x["session_id"] for x in world.manager.list_all_sessions()] == [old["session_id"]], "no session is made by itself"
    # the user chooses data again (here the example data of the template, "Continue"): the data of the OLD session was the upload, so this is other data: a NEW session
    take_example(world.view, DEMO)
    new = _sync(world.view, world.manager)
    assert new["session_id"] != old["session_id"]
    assert sr.copy_record(new)["content_sha256"] == rc.import_template(world.template, DEMO).content_sha256, "on the template as it is now"
    assert world.manager.scan_t3_ghosts(new["session_id"])[0] == []


def test_a_metadata_upload_is_not_carried_to_the_new_session(world):
    mapping = _upload_metadata(world)
    old = _on_upload(world, mapping)
    assert sr.current_metadata(old)["copy_path"] == mapping["metadata_schema"].rel
    _start(world)
    assert world.view.session_files(DEMO) == {}, "the metadata upload is not read by the new session"                   # MUTATION M10 fails here
    take_example(world.view, DEMO)
    new = _sync(world.view, world.manager)
    # D-1062: a session is ONE template content plus ONE set of main data; the template changed, so the same main data is a NEW session and the old one stays (D-1061)
    assert new["session_id"] != old["session_id"]
    assert world.manager.folder_of(old["session_id"]).is_dir()


def test_an_upload_shared_with_another_session_stays(world):
    """The same bytes are also held by a session of another recipe, in ITS folder (W4a: once per session, D-1034): that folder is byte-equal whatever the new session does."""
    mapping = _upload_main(world)
    old = _on_upload(world, mapping)
    other_id = sr.new_session_id()
    other_folder = world.manager.root / other_id
    files = {TABLE: {"path": str((world.tmp / "upload" / "Quality_metrics_small.tsv")), "sha256": mapping[TABLE].sha256}}
    held = session_data.take_into_session(other_folder, session_intake({TABLE: session_data.SessionFile(Path(files[TABLE]["path"]), "", mapping[TABLE].sha256, "q.tsv")}), files)
    sr.write_register(other_folder, sr.new_register("other", "b" * 64, files, session_id=other_id, source=sr.SOURCE_UPLOADED, intake=held))
    before = _tree(other_folder)
    _start(world)
    assert _tree(other_folder) == before, "the other session's folder is byte-equal"                                   # MUTATION M11 fails here
    assert (other_folder / mapping[TABLE].rel).is_file(), "the other session keeps its own copy"
    assert (other_folder / sr.REGISTER_FILE).is_file() and world.manager.folder_of(old["session_id"]).is_dir()


def test_the_question_says_the_new_session_starts_with_no_data(world):
    mapping = _upload_main(world)
    old = _on_upload(world, mapping)
    _edit_template(world.template)
    folder = world.manager.root / old["session_id"]
    tree = _tree(folder)
    question = tn.new_session_question(world.manager, old["session_id"], world.view.session_files(DEMO))
    assert question.kept_uploads == ("Quality_metrics_small.tsv",)
    text = " ".join(tn.question_lines(question, sessions_offered=True))
    assert "starts with no data" in text and "Quality_metrics_small.tsv" in text and "is not deleted" in text           # MUTATION M12 fails here
    contents = world.manager.session_contents([old["session_id"]])
    assert contents.files >= 1 and contents.template, "the folder holds the upload (and the copies of the example data) and the old template copy; they stay (the session is not deleted)"
    assert _tree(folder) == tree, "asking changes nothing"
    plain = tn.new_session_question(world.manager, old["session_id"])
    assert plain.kept_uploads == () and "files you uploaded" not in " ".join(tn.question_lines(plain, sessions_offered=True))


# -- nothing is built or drawn from a changed template before the answer (Eve, 2026-12-06) ---------------------------------------

def _home_status(world, gate=_passes):
    """What HOME asks before it builds or draws anything of the recipe (`view_data_status`), with a stand-in for the bootloader whose own data check passes."""
    from app.handlers.recipe_gate_handlers import view_data_status
    from app.modules.data_analysis_recipe_validator import DataStatus
    boot = SimpleNamespace(available_data_analysis_recipes=[DEMO], copy_gate=gate, data_status=lambda *a, **k: DataStatus())
    return view_data_status(boot, world.view, DEMO)


def test_a_changed_template_is_not_usable_until_the_answer(world):
    assert _home_status(world).usable, "an unchanged template: the session's copy runs as before"
    world.template.write_text("# a comment only\n" + world.template.read_text(encoding="utf-8"), encoding="utf-8")
    assert _home_status(world).usable, "a comment changes no content (D-0979): no notice, nothing withheld"
    _edit_template(world.template)
    status = _home_status(world)
    assert not status.usable and status.other[0].startswith(tn.CHANGED_WAITING), "withheld: nothing is built or drawn before the answer"        # MUTATION M13 fails here
    notice = _notice(world)
    tn.keep_my_copy(world.manager, notice)
    assert _home_status(world).usable, "Keep my copy: the view goes on with the session's own copy"
    assert world.view.recipe_run(DEMO).content_sha256 != rc.import_template(world.template, DEMO).content_sha256, "and it is the copy that runs, not the changed template"
    _edit_template(world.template, n=4)
    assert not _home_status(world).usable, "the template changed again: asked again"


def test_the_answer_start_new_makes_the_changed_template_usable_with_no_data(world):
    _edit_template(world.template)
    assert not _home_status(world).usable
    tn.start_new_session(world.manager, world.view, world.sid, DEMO, world.template, _passes)
    assert world.view.session_files(DEMO) == {}, "no data of the old session, no default data: the user chooses it"
    assert world.view.recipe_run(DEMO).content_sha256 == rc.import_template(world.template, DEMO).content_sha256, "the new session runs the template as it is now"
    assert world.view.recipe_run(DEMO).session_id == ""


def test_a_template_that_is_not_run_by_any_session_has_no_pending_notice(world):
    assert tn.pending(None, world.view, DEMO, _passes) is None, "no sessions folder"
    fresh = DataOrchestrator(world.recipes, copy_opener=rc.CopyOpener(world.manager), intake_dir=world.manager.new_intake_dir(), example_base=ROOT)
    assert tn.pending(world.manager, fresh, "", _passes) is None, "no recipe chosen"


# -- D-1062: a session is ONE template content plus ONE set of main data ----------------------------------------------------

def _same_data_new_template_session(world, n: int = 3) -> dict:
    """The template is edited and the view runs it fresh on the SAME example data as the old session: what HOME's sync does after "Start a new session" and the same files."""
    _edit_template(world.template, n)
    tn.start_new_session(world.manager, world.view, world.sid, DEMO, world.template, _passes)
    take_example(world.view, DEMO)
    return _sync(world.view, world.manager)


def test_a_changed_template_on_the_same_data_is_a_new_session_and_the_old_one_is_never_chosen(world):
    old_tree = _tree(world.manager.folder_of(world.sid))
    new = _same_data_new_template_session(world)
    assert new["session_id"] != world.sid, "D-1062: the same main data with another template content is another session"                  # fails without the change
    assert sr.copy_content_of(new) != sr.copy_content_of(world.register)
    assert _tree(world.manager.folder_of(world.sid)) == old_tree, "the old session is untouched"
    assert {s["session_id"] for s in world.manager.list_all_sessions()} == {world.sid, new["session_id"]}
    assert _home_status(world).usable, "the new session runs the template as it is: no notice"
    # find_session: each content finds its own session, an unknown content finds none
    files = files_now(world.view, DEMO)
    assert world.manager.find_session(DEMO, files, sr.copy_content_of(new))["session_id"] == new["session_id"]
    assert world.manager.find_session(DEMO, files, sr.copy_content_of(world.register))["session_id"] == world.sid
    assert world.manager.find_session(DEMO, files, "0" * 64) is None
    # `prefer` (the session the view was on) does not drag the new template into the old session
    again = world.manager.ensure_register(DEMO, files, copy=world.view.recipe_run(DEMO), prefer=world.sid)
    assert again["session_id"] == new["session_id"]


def test_two_sessions_of_one_template_on_the_same_data_each_restore_on_their_own_copy(world):
    old_copy = world.view.recipe_run(DEMO).content_sha256
    new = _same_data_new_template_session(world)
    for register in (world.manager.read_register(world.sid), new):
        run = world.manager.run_of_session(register)
        assert run.session_id == register["session_id"] and run.content_sha256 == sr.copy_content_of(register)
    assert world.manager.run_of_session(world.manager.read_register(world.sid)).content_sha256 == old_copy
    # a fresh view of the template as it is now opens the NEW session (not DuplicateSessions: the contents differ)
    fresh = _view(world.recipes, world.manager)
    assert fresh.recipe_run(DEMO).session_id == new["session_id"]


def test_the_same_content_on_the_same_data_is_still_one_session(world):
    again = _sync(_view(world.recipes, world.manager), world.manager)
    assert again["session_id"] == world.sid and len(world.manager.list_all_sessions()) == 1
    # two registers of one content and one data stay the error state
    clone = world.manager.root / sr.new_session_id()
    shutil.copytree(world.manager.folder_of(world.sid), clone)
    reg = __import__("json").loads((clone / sr.REGISTER_FILE).read_text(encoding="utf-8"))
    reg["session_id"] = clone.name
    (clone / sr.REGISTER_FILE).write_text(__import__("json").dumps(reg), encoding="utf-8")
    from app.modules.session_manager import DuplicateSessions
    with pytest.raises(DuplicateSessions):
        world.manager.find_session(DEMO, files_now(world.view, DEMO), sr.copy_content_of(world.register))


def test_deleting_one_of_two_sessions_of_a_template_leaves_the_other(world):
    new = _same_data_new_template_session(world)
    shutil.rmtree(world.manager.folder_of(new["session_id"]))
    assert [s["session_id"] for s in world.manager.list_all_sessions()] == [world.sid]
    assert _tree(world.manager.folder_of(world.sid)), "the old session still holds its files"


def test_a_metadata_update_keeps_the_session_of_the_template(world):
    mapping = _upload_metadata(world)
    held = world.view.session_files(DEMO)
    world.view.set_session_files(DEMO, {**held, **{t: mapping["metadata_schema"] for t in ("metadata_schema",)}})
    again = _sync(world.view, world.manager)
    assert again["session_id"] == world.sid, "the metadata is a version inside the session: same template content, same main data"
