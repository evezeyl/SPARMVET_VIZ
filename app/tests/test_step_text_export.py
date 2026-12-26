"""A changed heading or sentence and the export (item 649, D-2063): nothing is built again when the recipe is loaded; the first press builds the tables, stops and says the old and
the new words; the next press exports them. No browser: the real download generator of `export_handlers.py` on a tiny recipe.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_step_text_export.py -q
"""
import contextlib
import io
import zipfile
from types import SimpleNamespace

import pytest
from shiny import reactive, render

from app.handlers import export_handlers
from app.modules.step_text_check import changed_lines, read_record, record_path
from app.tests.test_cache_chain import World
from app.tests.test_export_download_path import _Bootloader, _download_function, _run
from utils.table_keys import clear_data_analysis_recipe_cache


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
    world.write_data_analysis_recipe(steps_tier1=[{"action": "polars_unique", "subset": ["sample_id"], "keep": "first", "maintain_order": True,
                                                   "ui_label": heading, "description": sentence}])
    clear_data_analysis_recipe_cache()


class _Page:
    """What the download sends to the browser."""

    def __init__(self):
        self.sent = []

    async def send_custom_message(self, name, message):
        self.sent.append((name, message))


def _page(world, monkeypatch):
    """One page of the app: its export button. A second call is another tab, or the page after a reload."""
    notes = []
    browser = _Page()
    function = _download_function(world, world.orch.compute_data_analysis_recipe_keys("tiny"), notes, monkeypatch, session=browser)
    function.browser = browser
    return function, notes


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


def test_the_texts_are_recorded_when_the_recipe_is_first_opened_and_never_written_over_there(tmp_path, monkeypatch):
    """Without an export before: open, change the words, open again, export: it stops."""
    world = World(tmp_path)
    _write(world)
    opened = []
    for attempt in range(2):
        effects = {}
        monkeypatch.setattr(render, "download", lambda *a, **k: (lambda fn: fn))
        monkeypatch.setattr(reactive, "Effect", lambda fn, _to=effects: _to.setdefault(fn.__name__, fn))
        monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
        monkeypatch.setattr(reactive, "effect", lambda fn=None, **k: fn if fn is not None else (lambda f: f))
        monkeypatch.setattr(reactive, "isolate", contextlib.nullcontext)
        monkeypatch.setattr(reactive, "Value", _Value)
        export_handlers.define_export_server(
            SimpleNamespace(import_bundle_upload=None, export_field_change=None), lambda fn: fn, None,
            bootloader=_Bootloader(world, ("export_enabled",)), orchestrator=world.orch, viz_factory=None, current_app_features=SimpleNamespace(get=lambda: "qa"),
            active_cfg=lambda: None, tier1_anchor=None, home_state=None, safe_input=lambda _i, key, default: default, view_keys=lambda: None)
        effects["_record_the_texts_first_shown"]()
        opened.append(read_record(record_path(_Bootloader(world).get_app_folder("tables"), "tiny", "")))
        _write(world, "Second words")
    assert opened[0] == opened[1] == {"T1:C": [["Keep one line", "The first of each id."]]}
    monkeypatch.undo()
    assert "Second words" in _stopped(_press(_page(world, monkeypatch)[0]))


def test_the_lines_say_what_changed_came_and_went():
    old = {"T1:a": [["One", "s"], ["Two", ""]], "T2:gone": [["X", ""]]}
    new = {"T1:a": [["One", "t"], ["Three", "u"], ["Four", ""]]}
    assert changed_lines(old, new, lambda p: p) == [
        "T1:a: the sentence under 'One' was 's' and is now 't'.",
        "T1:a: the heading 'Two' is now 'Three' (sentence: 'u').",
        "T1:a: a new heading 'Four'.",
        "T2:gone: the heading 'X' is gone.",
    ]
    assert changed_lines(old, old, lambda p: p) == []


def test_a_record_that_cannot_be_read_counts_as_nothing_checked(tmp_path):
    path = tmp_path / "r.json"
    assert read_record(path) is None
    path.write_text("{not json")
    assert read_record(path) == {}
