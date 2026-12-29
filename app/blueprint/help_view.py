"""The help "?" of an action of a step or a component of a layer (D-1154): our summary and description, what differs from the engine, and, folded, the help of
the function it wraps. The texts are those of the libraries (`engine_help_of_action`, `engine_help_of_component`); nothing is added and no link is made.

Every text is shown as plain text (a docstring is never read as HTML or markdown). The "?" is a button of the page only: it opens and closes in the browser,
so no form is drawn again and what is typed stays; `data-aside` tells the script of `drawn_for.py` that a click on it is not a click on the form.

# @deps
# provides: function:help_parts
# consumes: libs/transformer/src/transformer/actions/texts.py (engine_help_of_action), libs/viz_factory/src/viz_factory/summaries.py (engine_help_of_component), app/blueprint/words.py
# consumed_by: app/blueprint/screen.py, app/blueprint/form_panels.py, app/tests/test_blueprint_field_help.py
# doc: .claude/design/spaces/BLUEPRINT.md (section 8.3)
# @end_deps
"""
from __future__ import annotations

from functools import lru_cache
from typing import Any, Dict, List, Optional, Tuple

from shiny import ui

from app.blueprint import words
from transformer.actions.base import AVAILABLE_WRANGLING_ACTIONS
from transformer.actions.texts import engine_help_of_action
from viz_factory.registry import PLOT_COMPONENTS
from viz_factory.summaries import engine_help_of_component

_TOGGLE = ("var p=document.getElementById(this.getAttribute('aria-controls'));var closed=p.hidden;p.hidden=!closed;"
           "this.setAttribute('aria-expanded',closed?'true':'false');")


@lru_cache(maxsize=256)
def _help_of(kind: str, name: str) -> Optional[Dict[str, Any]]:
    """The help of a registered name, None when the registry of `kind` ("action" or "component") does not hold it."""
    if kind == "action":
        return engine_help_of_action(name) if name in AVAILABLE_WRANGLING_ACTIONS else None
    return engine_help_of_component(name) if name in PLOT_COMPONENTS else None


def _content(kind: str, name: str) -> List[Any]:
    found = _help_of(kind, name)
    if found is None:
        return [ui.div(words.HELP_UNKNOWN.format(name=name))]
    out: List[Any] = []
    if found["summary"]:
        out.append(ui.div(ui.strong(found["summary"])))
    if found["description"]:
        out.append(ui.div(found["description"]))
    if not (found["summary"] or found["description"]):
        out.append(ui.div(words.HELP_NO_DESCRIPTION))
    if found["not_exposed"]:
        out.append(ui.div(words.HELP_NOT_OFFERED, ui.tags.ul(*(ui.tags.li(f"{key}: {why}") for key, why in found["not_exposed"].items()))))
    wraps = found["wraps"]
    function = ".".join([wraps[0]["lib"], *wraps[0].get("attr_path", [])]) if wraps else ""
    if found["engine_help"].strip():
        out.append(ui.tags.details(ui.tags.summary(words.HELP_ENGINE.format(function=function)), ui.tags.pre(found["engine_help"])))
    else:
        out.append(ui.div(words.HELP_ENGINE_EMPTY.format(function=function) if function else words.HELP_NOTHING_WRAPPED))
    return out


def help_parts(kind: str, name: str, dom_id: str, place: str) -> Tuple[Any, Any]:
    """(the "?" button, the closed box of the help it opens) for the action or component `name`; `dom_id` is one of the page, made by the app; `place` says in words which step or layer it is,
    so that two of the same name are told apart."""
    label = words.HELP_ON.format(place=place, name=name)
    button = ui.tags.button("?", type="button", class_="spv-bp-btn", onclick=_TOGGLE, title=label,
                            **{"aria-label": label, "aria-expanded": "false", "aria-controls": dom_id, "data-aside": "help"})
    box = ui.tags.div(*_content(kind, name), id=dom_id, class_="spv-bp-helptext", hidden="", role="region", **{"aria-label": label, "data-aside": "help"})
    return button, box


__all__ = ["help_parts"]
