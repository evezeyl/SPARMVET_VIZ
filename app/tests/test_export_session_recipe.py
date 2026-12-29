"""The recipe the server names with the session key it tells the Export panel (`export_session`, `_tell_the_page_its_session`).

The page (`export_ready.js`) takes a choice of the user as belonging to the session of the page only when the recipe of the selector is the recipe the key belongs to. The
server used to name the recipe the SELECTOR shows. When the app leaves the key as it was (the empty choice, a recipe that was refused: not usable, no data), the message was
"key of recipe A, recipe B" and the page took A's session for B's: a choice made then was remembered for A, silently (found by the review of audit-panel-stall, 2026-12-20).
The message now names the recipe the key belongs to: the recipe of the selector when the key changed, the one it had before when it did not.

Run: PYTHONPATH=. ./.venv/bin/python -m pytest app/tests/test_export_session_recipe.py -v
"""
import asyncio
import contextlib
from types import SimpleNamespace

import pytest
from shiny import reactive, render

from app.handlers import export_handlers
from app.handlers.export_handlers import recipe_of_shown_session


@pytest.mark.parametrize("previous, changed, selector, expected", [
    (None, True, "A", "A"),          # the first session of the page
    ("A", True, "B", "B"),           # the key changed: the selector's recipe owns the new key
    ("A", False, "B", "A"),          # the recipe B was refused, the key is still A's
    ("A", False, "", "A"),           # the empty choice, the key is still A's
    ("A", False, None, "A"),         # no selector on the page
    ("A", False, "A", "A"),
])
def test_the_recipe_of_the_shown_session(previous, changed, selector, expected):
    assert recipe_of_shown_session(previous, changed, selector) == expected


class _Value:
    """A reactive.Value without the reactive context (the effects are called by the test, one after the other)."""

    def __init__(self, value=None):
        self.value = value

    def get(self):
        return self.value

    def set(self, value):
        self.value = value


class _World:
    """define_export_server with its effects kept as plain functions, the messages to the page collected, and a selector, a state and a page-ready input that the test sets."""

    def __init__(self, monkeypatch):
        self.sent = []
        self.values = {"data_analysis_recipe_id": "A"}
        self.state = _Value({"session_id": "kA"})
        self.effects = {}

        class Session:
            async def send_custom_message(inner, name, message):
                self.sent.append((name, message))

        def collect(fn=None, **kwargs):
            def register(f):
                self.effects[f.__name__] = f
                return f
            return register(fn) if fn is not None else register

        monkeypatch.setattr(render, "download", lambda *a, **k: (lambda fn: fn))
        monkeypatch.setattr(reactive, "Effect", collect)
        monkeypatch.setattr(reactive, "Value", _Value)
        monkeypatch.setattr(reactive, "isolate", contextlib.nullcontext)
        monkeypatch.setattr(reactive, "event", lambda *a, **k: (lambda fn: fn))
        monkeypatch.setattr(reactive, "effect", collect)
        bootloader = SimpleNamespace(is_enabled=lambda flag: True, get_default_data_analysis_recipe=lambda: None)
        export_handlers.define_export_server(
            SimpleNamespace(import_bundle_upload=None, export_field_change=None), lambda fn: fn, Session(),
            bootloader=bootloader, orchestrator=None, viz_factory=None, current_app_features=SimpleNamespace(get=lambda: "qa"),
            active_cfg=lambda: None, tier1_anchor=lambda: None, home_state=self.state,
            chosen_recipe=lambda: self.values.get("data_analysis_recipe_id") or None, safe_input=lambda _input, key, default: self.values.get(key, default))

    def tell(self):
        asyncio.run(self.effects["_tell_the_page_its_session"]())
        return self.sent[-1][1]


def test_a_refused_recipe_leaves_the_key_and_the_message_still_names_the_recipe_of_that_key(monkeypatch):
    world = _World(monkeypatch)
    world.effects["_follow_the_session_key"]()
    first = world.tell()
    assert (first["key"], first["recipe"]) == ("kA", "A")
    world.values["data_analysis_recipe_id"] = "B"          # B is refused: the app leaves the session key as it was
    refused = world.tell()
    assert refused["key"] == "kA"
    assert refused["recipe"] == "A", "the message named the recipe of the selector for the key of another recipe: the page takes A's session for B's"


def test_the_empty_choice_leaves_the_key_and_the_message_names_the_recipe_of_that_key(monkeypatch):
    world = _World(monkeypatch)
    world.effects["_follow_the_session_key"]()
    world.tell()
    world.values["data_analysis_recipe_id"] = ""
    message = world.tell()
    assert (message["key"], message["recipe"]) == ("kA", "A")


def test_a_recipe_with_its_own_session_is_named_when_the_key_changes(monkeypatch):
    world = _World(monkeypatch)
    world.effects["_follow_the_session_key"]()
    world.tell()
    world.values["data_analysis_recipe_id"] = "B"
    world.state.set({"session_id": "kB"})
    world.effects["_follow_the_session_key"]()
    message = world.tell()
    assert (message["key"], message["recipe"]) == ("kB", "B")
