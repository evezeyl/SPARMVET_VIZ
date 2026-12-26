"""A changed heading or sentence and the export (item 649, D-2063): nothing is built again when the recipe is loaded; the first press builds the tables, stops and says the old and
the new words; the next press exports them. No browser: the real download generator of `export_handlers.py` on a tiny recipe.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_step_text_export.py -q
"""
import io
import zipfile
from pathlib import Path

import pytest
import yaml

from app.modules.example_data_use import take_example_data
from app.modules.orchestrator import DataOrchestrator
from app.modules.recipe_copy import CopyOpener
from app.modules.session_data import session_intake
from app.modules.session_manager import SessionManager
from app.modules.step_text_check import add_state, changed_lines, read_record, record_path
from app.tests.test_cache_chain import World
from app.tests.test_export_download_path import _Bootloader, _download_function, _run
from utils.portable_names import name_length_problem
from utils.table_keys import clear_data_analysis_recipe_cache, dataset_file_hashes


class _Value:
    """A reactive.Value without the reactive context."""

    def __init__(self, value=None):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


@pytest.fixture(autouse=True)
def _fresh_cache():
    clear_data_analysis_recipe_cache()
    yield
    clear_data_analysis_recipe_cache()


def _write(world, heading="Keep one line", sentence="The first of each id."):
    """A recipe whose one step has this heading and sentence; None for neither."""
    step = {"action": "polars_unique", "subset": ["sample_id"], "keep": "first", "maintain_order": True}
    if heading is not None:
        step.update(ui_label=heading, description=sentence)
    world.write_data_analysis_recipe(steps_tier1=[step])
    clear_data_analysis_recipe_cache()


class _Page:
    """What the download sends to the browser."""

    def __init__(self):
        self.sent = []

    async def send_custom_message(self, name, message):
        self.sent.append((name, message))

    def ns(self, name):
        return name

    def _send_progress(self, kind, message):
        """The bar of the export (item 657) writes to the page too; nothing here reads it."""


def _page(world, monkeypatch):
    """One page of the app: its export button. A second call is another tab, or the page after a reload."""
    notes = []
    browser = _Page()
    function = _download_function(world, world.orch.compute_data_analysis_recipe_keys("tiny"), notes, monkeypatch, session=browser)
    function.browser = browser
    return function, notes


def _load_page(world, monkeypatch):
    """One page of the app as it is wired: its own SessionManager and CopyOpener, so it runs the flat copy of the template of its own session, never the file the maker edits."""
    clear_data_analysis_recipe_cache()
    manager = SessionManager(world.root / "user")
    orchestrator = DataOrchestrator(world.data_analysis_recipes_dir, example_base=world.root)
    orchestrator.copy_opener = CopyOpener(manager)
    orchestrator.intake_dir = manager.new_intake_dir()
    take_example_data(orchestrator, "tiny")
    orchestrator.recipe_file("tiny")
    run = orchestrator.recipe_run("tiny")
    files = orchestrator.source_files_of_raw("tiny", yaml.safe_load(Path(orchestrator.recipe_file("tiny")).read_text()))
    hashes = dataset_file_hashes(files)
    described = {table: {"path": str(path), "sha256": hashes[table]} for table, path in files.items()}
    register = manager.ensure_register("tiny", described, copy=run, intake=session_intake(orchestrator.session_files("tiny")) or None)
    orchestrator.set_recipe_run("tiny", manager.run_of_session(register))
    world.orch = orchestrator
    notes = []
    browser = _Page()
    function = _download_function(world, orchestrator.compute_data_analysis_recipe_keys("tiny"), notes, monkeypatch, home_state=_Value({"session_id": register["session_id"]}),
                                  session_manager=manager, session=browser)
    function.browser, function.session_id, function.orchestrator, function.notes = browser, register["session_id"], orchestrator, notes
    return function


def _exports(world, page) -> bool:
    world.orch = page.orchestrator
    return not _stopped(_press(page))


def _record(world) -> Path:
    return record_path(_Bootloader(world).get_app_folder("logs"), "tiny")


def _notice_shown(function) -> None:
    """The page has shown the last notice of changed texts and says so (export_ready.js)."""
    number = [message["n"] for name, message in function.browser.sent if name == "export_texts_notice"][-1]
    function.page_values["export_notice_seen"] = number


def _press(function) -> zipfile.ZipFile:
    yielded = _run(function)
    assert len(yielded) == 1
    return zipfile.ZipFile(io.BytesIO(yielded[0]))


def _stopped(archive) -> str:
    """The words of the file that stands for an export that was not made, "" for a bundle."""
    return archive.read("EXPORT_NOT_CREATED.txt").decode() if archive.namelist() == ["EXPORT_NOT_CREATED.txt"] else ""


def _holds(archive, words: str) -> bool:
    return any(words.encode() in archive.read(name) for name in archive.namelist())


def _tables(world):
    folder = world.root / "user"
    return {p.name: p.stat().st_mtime_ns for p in folder.rglob("*.parquet") if "audit" not in p.name}


def _world_checked(tmp_path, monkeypatch) -> World:
    """A recipe with a heading that was exported once: its texts are the checked ones."""
    world = World(tmp_path)
    _write(world)
    page, _ = _page(world, monkeypatch)
    assert not _stopped(_press(page))
    return world


def test_a_change_of_text_alone_builds_no_table_again(tmp_path, monkeypatch):
    world = _world_checked(tmp_path, monkeypatch)
    before = _tables(world)
    assert before
    _write(world, "Keep a single line", "Another sentence.")
    keys = world.orch.compute_data_analysis_recipe_keys("tiny")
    world.orch.materialize_tier1("tiny", "C", next((world.root / "user").rglob("tiny@C.parquet")), keys=keys).collect()
    assert _tables(world) == before


def test_the_first_press_builds_again_stops_and_says_old_and_new_and_the_second_exports_the_new_words(tmp_path, monkeypatch):
    world = _world_checked(tmp_path, monkeypatch)
    _write(world, "Keep a single line", "Another sentence.")
    before = _tables(world)
    page, notes = _page(world, monkeypatch)
    first = _press(page)
    words = _stopped(first)
    assert "The export has not been made." in words
    for text in ("Keep one line", "The first of each id.", "Keep a single line", "Another sentence."):
        assert text in words, words
    assert notes[-1][0] == "warning" and "Keep a single line" in notes[-1][1]
    after = _tables(world)
    _notice_shown(page)
    assert set(after) == set(before) and all(after[name] != before[name] for name in after), "the tables were not built again"
    assert not list((world.root / "user").rglob(".again_*"))
    second = _press(page)
    assert not _stopped(second) and _holds(second, "Keep a single line") and not _holds(second, "Keep one line")
    assert not _stopped(_press(page))
    assert not _stopped(_press(_page(world, monkeypatch)[0])), "nothing changed since the checked export: nothing is asked"


def test_one_more_change_between_the_two_presses_asks_again(tmp_path, monkeypatch):
    world = _world_checked(tmp_path, monkeypatch)
    _write(world, "Second words")
    page, _ = _page(world, monkeypatch)
    assert "Second words" in _stopped(_press(page))
    _write(world, "Third words")
    stale = _stopped(_press(page))
    assert "changed on disk after this view was opened" in stale, "a page that shows the older words exported"
    reloaded, _ = _page(world, monkeypatch)
    words = _stopped(_press(reloaded))
    assert "Third words" in words and "Keep one line" in words, "the old words are the ones last checked"
    _notice_shown(reloaded)
    assert not _stopped(_press(reloaded))


def test_a_reload_between_the_two_presses_asks_again(tmp_path, monkeypatch):
    world = _world_checked(tmp_path, monkeypatch)
    _write(world, "Second words")
    assert _stopped(_press(_page(world, monkeypatch)[0]))
    reloaded, _ = _page(world, monkeypatch)
    assert "Second words" in _stopped(_press(reloaded))
    _notice_shown(reloaded)
    assert not _stopped(_press(reloaded))


def test_two_tabs_each_is_told_until_one_of_them_has_exported(tmp_path, monkeypatch):
    world = _world_checked(tmp_path, monkeypatch)
    _write(world, "Second words")
    one, _ = _page(world, monkeypatch)
    two, _ = _page(world, monkeypatch)
    assert _stopped(_press(one))
    assert _stopped(_press(two)), "the other tab exported on its first press"
    _notice_shown(one)
    assert _stopped(_press(two)), "the notice shown on one tab counted for the other"
    _notice_shown(two)
    assert not _stopped(_press(one))
    assert not _stopped(_press(two))


def test_two_presses_at_once_make_no_export_and_a_press_after_the_notice_does(tmp_path, monkeypatch):
    """A double click, or the address of the button used again: the second request is there before the page has shown the notice (item 649: she gets time to read)."""
    world = _world_checked(tmp_path, monkeypatch)
    _write(world, "Second words")
    page, _ = _page(world, monkeypatch)
    assert _stopped(_press(page))
    built = _tables(world)
    assert "Second words" in _stopped(_press(page)), "a press that came before the notice was shown exported"
    assert _tables(world) == built, "the queued press built the tables once more"
    _notice_shown(page)
    assert not _stopped(_press(page))


def test_a_notice_seen_for_older_words_does_not_count_for_newer_ones(tmp_path, monkeypatch):
    world = _world_checked(tmp_path, monkeypatch)
    _write(world, "Second words")
    page, _ = _page(world, monkeypatch)
    assert _stopped(_press(page))
    _notice_shown(page)
    seen = page.page_values["export_notice_seen"]
    _write(world, "Third words")
    again, _ = _page(world, monkeypatch)
    again.page_values["export_notice_seen"] = seen + 5
    assert "Third words" in _stopped(_press(again)), "a number the server did not give for these words let the export through"


def test_going_back_to_the_checked_words_asks_nothing(tmp_path, monkeypatch):
    world = _world_checked(tmp_path, monkeypatch)
    _write(world, "Second words")
    _write(world)
    assert not _stopped(_press(_page(world, monkeypatch)[0]))


def _words(steps, columns=None) -> dict:
    """The texts of a recipe in the form the record holds them."""
    return {"texts": steps, "columns": columns or {}}


def test_the_lines_say_what_changed_came_and_went():
    old = {"T1:a": [["One", "s"], ["Two", ""]], "T2:gone": [["X", ""]]}
    new = {"T1:a": [["One", "t"], ["Three", "u"], ["Four", ""]]}
    assert changed_lines(_words(old), _words(new), lambda p: p) == [
        "T1:a: the sentence under 'One' was 's' and is now 't'.",
        "T1:a: the heading 'Two' is now 'Three' (sentence: 'u').",
        "T1:a: a new heading 'Four'.",
        "T2:gone: the heading 'X' is gone.",
    ]
    assert changed_lines(_words(old), _words(old), lambda p: p) == []


def test_the_record_that_cannot_be_read_is_not_taken_for_no_record(tmp_path):
    path = tmp_path / "r.json"
    assert read_record(path) is None
    path.write_text("{not json")
    assert read_record(path) == []
    path.write_text('{"states": "nonsense"}')
    assert read_record(path) == []


def test_in_the_wired_app_the_edited_words_that_arrive_with_a_new_session_are_told(tmp_path, monkeypatch):
    """Item 649: a page runs the copy of its session, so the new words come with a new session; a record per session would never stop."""
    world = World(tmp_path)
    _write(world)
    old = _load_page(world, monkeypatch)
    assert _exports(world, old)
    _write(world, "Second words")
    assert _exports(world, old), "the old copy shows the words it has checked"
    new = _load_page(world, monkeypatch)
    assert new.session_id != old.session_id
    world.orch = new.orchestrator
    words = _stopped(_press(new))
    assert "Second words" in words and "Keep one line" in words, words
    _notice_shown(new)
    assert _exports(world, new)
    assert _exports(world, old), "the two sessions ask in turn"
    assert _exports(world, new), "the two sessions ask in turn"
    assert _exports(world, _load_page(world, monkeypatch))


@pytest.mark.parametrize("damage", ["{not json", '{"states": []}', '{"states": [{"hash": 1}]}'])
def test_a_damaged_record_asks_once_and_then_holds_the_words(tmp_path, monkeypatch, damage):
    world = _world_checked(tmp_path, monkeypatch)
    _record(world).write_text(damage)
    page, _ = _page(world, monkeypatch)
    words = _stopped(_press(page))
    assert "cannot be read" in words and "Keep one line" in words, words
    _notice_shown(page)
    assert not _stopped(_press(page))
    assert not _stopped(_press(_page(world, monkeypatch)[0]))


def test_a_record_that_cannot_be_written_asks_and_the_export_is_not_lost(tmp_path, monkeypatch):
    world = World(tmp_path)
    _write(world)
    folder = _record(world).parent
    folder.parent.mkdir(parents=True, exist_ok=True)
    folder.write_text("a file where the folder of the records should be")
    for _ in range(2):      # a reload asks again: nothing can be kept
        page, notes = _page(world, monkeypatch)
        assert "cannot be kept" in _stopped(_press(page))
        _notice_shown(page)
        assert not _stopped(_press(page)), "the export was lost"
        assert any(kind == "warning" and "cannot be kept" in text for kind, text in notes[1:]), notes


def test_a_recipe_without_headings_is_never_asked_about_and_a_first_heading_is(tmp_path, monkeypatch):
    world = World(tmp_path)
    _write(world, None, None)
    assert not _stopped(_press(_page(world, monkeypatch)[0]))
    _write(world, "A first heading")
    assert "a new heading 'A first heading'" in _stopped(_press(_page(world, monkeypatch)[0]))


def test_the_record_keeps_the_last_checked_words_last_and_not_for_ever(tmp_path):
    path = tmp_path / "r.json"
    for number in range(25):
        add_state(path, _words({"T1:a": [[f"h{number}", ""]]}))
    add_state(path, _words({"T1:a": [["h7", ""]]}))
    states = read_record(path)
    assert len(states) == 20 and states[-1]["texts"] == {"T1:a": [["h7", ""]]} and len({state["hash"] for state in states}) == 20
    assert not list(tmp_path.glob("*.tmp"))


def test_a_recipe_id_too_long_for_a_file_name_still_has_its_own_record(tmp_path):
    long = "p\u00e5" * 60      # 120 letters, 420 characters as an ASCII token
    path, other = record_path(tmp_path, long + "a"), record_path(tmp_path, long + "b")
    assert path != other and name_length_problem(path.name) is None and len(path.name) <= 122
    add_state(path, _words({"T1:a": [["h", ""]]}))
    assert read_record(path)[-1]["texts"] == {"T1:a": [["h", ""]]} and read_record(other) is None
    assert record_path(tmp_path, "short").name == "short.json"
