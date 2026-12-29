"""The help "?" of a step or a layer (D-1154, `app/blueprint/help_view.py`): every registered action and plot component has a text; nothing is read as HTML.

# @deps
# consumes: app/blueprint/help_view.py
# @end_deps
"""
import re

import pytest
from shiny import ui

from app.blueprint import help_view, words
from transformer.actions.base import AVAILABLE_WRANGLING_ACTIONS
from viz_factory.registry import PLOT_COMPONENTS

ENTRIES = [("action", n) for n in sorted(AVAILABLE_WRANGLING_ACTIONS)] + [("component", n) for n in sorted(PLOT_COMPONENTS)]


def rendered(kind: str, name: str) -> tuple:
    button, box = help_view.help_parts(kind, name, "h1", "step 2")
    return str(button), str(box)


def said(html: str) -> str:
    return " ".join(re.sub(r"<[^>]+>", " ", html).split())


def test_the_registries_are_loaded():
    assert len(ENTRIES) > 100 and {kind for kind, _ in ENTRIES} == {"action", "component"}


@pytest.mark.parametrize("kind, name", ENTRIES, ids=[n for _, n in ENTRIES])
def test_every_action_and_component_has_a_help_text(kind, name):
    button, box = rendered(kind, name)
    assert f'aria-label="{words.HELP_ON.format(place="step 2", name=name)}"' in button and 'aria-expanded="false"' in button and 'type="button"' in button
    assert "hidden" in box and 'id="h1"' in box
    found = help_view._help_of(kind, name)
    assert (found["summary"] or found["description"]).strip()                                    # our own words
    assert words.HELP_UNKNOWN.split("{")[0] not in box
    if found["engine_help"].strip():
        assert re.search(r"<details>\s*<summary>Help of [\w.]+, as its authors wrote it</summary>\s*<pre>\s*\S", box), "folded, with a text"
    else:
        assert "It has no engine help of its own" in said(box) and "<pre>" not in box
    assert "<a " not in box                                                                       # no link is made


def test_the_help_text_is_shown_as_text_and_never_as_html(monkeypatch):
    monkeypatch.setattr(help_view, "_help_of", lambda kind, name: {"summary": "<b>s</b>", "description": "<script>alert(1)</script>", "wraps": [{"lib": "polars", "attr_path": ["x"]}],
                                                                   "engine_help": "see <https://example.org> <img src=x onerror=alert(1)>", "not_exposed": {"k": "<i>why</i>"}})
    box = rendered("action", "x")[1]
    assert "<script" not in box and "<img" not in box and "<b>" not in box and "<i>" not in box
    assert "&lt;script&gt;" in box and "&lt;img" in box and "&lt;i&gt;why" in box


def test_what_differs_from_the_engine_is_shown():
    name = next(n for k, n in ENTRIES if help_view._help_of(k, n)["not_exposed"])
    kind = "action" if name in AVAILABLE_WRANGLING_ACTIONS else "component"
    found = help_view._help_of(kind, name)
    text = said(rendered(kind, name)[1])
    assert words.HELP_NOT_OFFERED in text and next(iter(found["not_exposed"])) in text


def test_a_name_the_app_does_not_know_says_so_and_does_not_fail():
    for kind in ("action", "component"):
        assert words.HELP_UNKNOWN.format(name="no_such") in said(rendered(kind, "no_such")[1])
