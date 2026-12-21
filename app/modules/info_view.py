"""The Info panel content, one renderer for HOME (the open recipe) and the Gallery (the example shown).

HOME's panel type `data_analysis_recipe_info` and the Gallery's `gallery_info` both call `info_view_ui`: the same lines, the same
indentation, the same classes (D-0902, D-0917: a Gallery example shows its info in the same place and the same way as a HOME recipe).
The Gallery passes `link_keys` (keys whose value is a web address are shown as a link) and `labels` (a key shown under another word);
HOME passes neither, so its panel is unchanged.

App layer (it builds Shiny tags); the lines come from `data_analysis_recipe_info.info_lines` (pure).

Consumed by: app/handlers/home_theater.py, app/handlers/gallery_handlers.py.
If deleted: the Info panels of HOME and the Gallery show nothing.
"""
from __future__ import annotations

from typing import Any, Iterable, Mapping, Optional

from shiny import ui

from app.modules.data_analysis_recipe_info import info_lines


GALLERY_INFO_LINK_KEYS = ("contact", "source_url")
GALLERY_INFO_LABELS = {"contact": "Contact", "source_url": "Method source"}  # D-0990, D-0937 (words PROVISIONAL)


def info_view_ui(info: Any, *, empty_text: str, link_keys: Iterable[str] = (), labels: Optional[Mapping[str, str]] = None,
                 footer: Any = None):
    """The lines of `info` as the Info panel shows them; `empty_text` when there is nothing to show."""
    try:
        lines = info_lines(info)
    except Exception as exc:      # PROVISIONAL words: a fault must not read as "no info" (D-0050); the panel says that the info could not be shown, and why
        return ui.div(ui.tags.small(f"The info of this recipe cannot be shown: {type(exc).__name__}: {exc}", class_="text-danger"), class_="p-1")
    if not lines:
        return ui.div(ui.tags.small(empty_text, class_="text-muted"), class_="p-1")
    links = set(link_keys)
    names = dict(labels or {})
    rows = []
    for depth, label, value in lines:
        shown = names.get(label, label)
        if value is not None and label in links and value.startswith(("http://", "https://")):
            value_tag = ui.tags.small(": ", ui.tags.a(value, href=value, target="_blank", rel="noopener noreferrer"))
        else:
            value_tag = ui.tags.small(": " + value) if value is not None else None
        rows.append(ui.div(
            ui.tags.small(shown, class_="text-muted"),
            *([value_tag] if value_tag is not None else []),
            style=f"margin-left:{depth * 12}px;",
            class_="data-analysis-recipe-info-line",
        ))
    if footer is not None:
        rows.append(footer)
    return ui.div(*rows, class_="p-1")
