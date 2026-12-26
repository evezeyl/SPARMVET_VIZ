"""The page of the guide of a recipe, one component for HOME ("?Recipe guide") and for BLUEPRINT (the tab "Guide"): the notices the app owes the reader, the author's text, and the
places and steps read from the recipe itself (D-1637). Which guide file and which recipe are read is the caller's: HOME takes the copy its view runs, BLUEPRINT the draft's.

A guide is text from somebody else: it reaches the page only through `app/shared/safe_markdown.py`, so nothing in it runs, HTML is shown as text and no picture is loaded (D-1662).
It is read only; nothing here writes a guide. Every sentence is PROVISIONAL.

# @deps
# provides: class:GuideView, class:NewerGuide, function:read_page, function:guide_page_ui, function:guide_text_html, function:without_relative_links, constant:NO_GUIDE, constant:WHY_A_GUIDE
# consumes: libs/utils/src/utils/recipe_guide.py (guide_name, guide_version, version_of, version_is_number, version_notice, form_notices, outline_of, layers), app/shared/safe_markdown.py
# consumed_by: app/modules/recipe_guide_view.py, app/handlers/recipe_guide_handlers.py, app/blueprint/guide_tab.py
# doc: .claude/design/spaces/HOME.md (the guide of the recipe), .claude/design/spaces/BLUEPRINT.md (the tab Guide)
# @end_deps
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from typing import Any, Optional, Sequence, Tuple

from shiny import ui

from app.shared.safe_markdown import external_links_new_tab, plain_markdown_html
from utils import recipe_guide

NO_GUIDE = "The author of this recipe wrote no guide, so there is no text that explains it."
WHY_A_GUIDE = ("Without a guide, you have no overall explanation by the author: what the recipe is for, what it does not show, or where your own filter belongs. "
               "Reasons written at single steps are shown below, when there are any. Do not rely on a figure before you know these: ask whoever wrote the recipe.")      # item 631, PROVISIONAL words
_OUTLINE_FAILED = "The places and steps of the recipe cannot be listed here ({why})."

_ANCHOR = re.compile(r"<a\b([^>]*)>(.*?)</a>", re.IGNORECASE | re.DOTALL)
_HAS_HREF = re.compile(r"\bhref\s*=", re.IGNORECASE)
_KEPT_HREF = re.compile(r"""\bhref\s*=\s*["']?\s*(?:(?:https?:)?//|#|mailto:)""", re.IGNORECASE)


@dataclass(frozen=True)
class NewerGuide:
    """Another guide than the one on the page, to read below it (item 636): what it is (`note`), the version it was written for when that is another one (`version_line`), and its text or why it
    cannot be shown."""
    note: str
    version_line: str = ""
    text: str = ""
    problem: str = ""


@dataclass(frozen=True)
class GuideView:
    """The guide page of one recipe. `file_name`: the name of the guide of this recipe, there or not. `text`: the author's text ("" when there is none to show). `data`: the bytes of the guide, for the
    export. `missing`: the recipe has no guide. `notices`: the sentences to tell, in order. `outline`: the places and steps read from the recipe; `outline_problem`: why they cannot be listed."""
    recipe_id: str
    file_name: str
    text: str = ""
    data: bytes = b""
    missing: bool = False
    notices: Tuple[str, ...] = ()
    outline: Tuple[recipe_guide.PlaceOutline, ...] = ()
    outline_problem: str = ""
    newer: Optional[NewerGuide] = None
    newer_word: str = ""      # "newer" or "different" when the recipe has another guide than the session keeps (also where there is no second text to read)


def read_page(recipe_id: str, guide: Optional[recipe_guide.Guide], raw: Any, *, told: Sequence[str] = (), unread: str = "") -> GuideView:
    """The page of `guide` (None: the recipe has none) for the recipe `raw` (resolved). `told`: sentences of the caller, told first. `unread`: why the recipe cannot be read now; then nothing is said
    about its version or its steps. Never raises for a fault of the guide."""
    notices = list(told)
    if guide is None:
        notices.append(NO_GUIDE)
    elif guide.problem:
        notices.append(guide.problem)
    else:
        if not unread:
            version = recipe_guide.version_notice(recipe_guide.guide_version(guide.text), recipe_guide.version_of(raw), recipe_guide.version_is_number(raw))
            notices += [version] if version else []
        notices += recipe_guide.form_notices(guide.text)
    outline: Tuple[recipe_guide.PlaceOutline, ...] = ()
    failed = unread
    if not unread:
        try:
            outline = tuple(recipe_guide.outline_of(raw))
        except Exception as error:      # noqa: BLE001 - a recipe that cannot be drawn as a graph has its own error where it is run; the author's text is still shown
            failed = _OUTLINE_FAILED.format(why=error)
    return GuideView(recipe_id, recipe_guide.guide_name(recipe_id), guide.text if guide else "", guide.data if guide else b"", guide is None, tuple(notices), outline, failed)


def without_relative_links(html: str) -> str:
    """A link of a guide that is not a web address, a mail address or a place in the page leads nowhere in the app (the guide is one text in a page, not a folder of files): it is shown as its text, with no link."""
    return _ANCHOR.sub(lambda m: m.group(0) if not _HAS_HREF.search(m.group(1)) or _KEPT_HREF.search(m.group(1)) else m.group(2), html)


def guide_text_html(text: str, *, mark: Optional[Tuple[int, str]] = None) -> str:
    """The author's text as page markup. `mark`: (line of the file, from 1; a word) to frame the part of the text written on that line and to mark the word in it."""
    return without_relative_links(external_links_new_tab(plain_markdown_html(text, mark=mark)))


DETAILS_SUMMARY = "Details: more about the data, the steps and the figures"      # PROVISIONAL words


def _text_ui(text: str, mark: Optional[Tuple[int, str]]):
    """The author's text: the quick guide open, the details folded (items 692, 693); a guide with no layers as one text. The fold is opened when the framed line is in it."""
    parts = recipe_guide.layers(text)
    if not parts.details:
        return ui.div(ui.HTML(guide_text_html(text, mark=mark)), class_="spv-guide-text")
    inside = mark is not None and mark[0] >= parts.offset
    return ui.TagList(
        ui.div(ui.HTML(guide_text_html(parts.quick, mark=None if inside else mark)), class_="spv-guide-text"),
        ui.tags.details(
            ui.tags.summary(DETAILS_SUMMARY),
            ui.div(ui.HTML(guide_text_html(parts.details, mark=(mark[0] - parts.offset, mark[1]) if inside else None)), class_="spv-guide-text"),
            open=True if inside else None,
            class_="spv-guide-details"))


def _place_ui(place):
    reads = f"reads {', '.join(place.reads)}" if place.reads else ""
    return ui.tags.li(
        ui.tags.span(place.title, class_="spv-guide-place"),
        ui.tags.span(f" ({'figure, ' if place.is_plot else ''}{reads})" if reads else "", class_="spv-guide-muted"),
        ui.div(f"Why: {place.why}") if place.why else None,
        ui.tags.ol(*[ui.tags.li(words, ui.div(f"Why this step: {comment}", class_="spv-guide-muted") if comment else None) for words, comment in place.steps]) if place.steps else None)


def _newer_ui(newer: NewerGuide):
    """The other guide in a closed fold, at the END of the page: its text never stands between the notices and the session's own text."""
    return ui.tags.details(
        ui.tags.summary("Read the other guide"),
        ui.div(newer.version_line, class_="spv-guide-note") if newer.version_line else None,
        ui.div(newer.problem, class_="spv-guide-note") if newer.problem else None,
        ui.div(ui.HTML(guide_text_html(newer.text)), class_="spv-guide-text") if newer.text else None,
        class_="spv-guide-newer")


def guide_page_ui(view: GuideView, *, mark: Optional[Tuple[int, str]] = None, writer_note: str = ""):
    """The page: the notices, the author's text, the places and steps of the recipe (open when the author wrote nothing). `writer_note`: what BLUEPRINT says to the one
    who writes the recipe when there is no guide, instead of what a reader is told."""
    notices = view.notices
    missing_note = WHY_A_GUIDE if view.missing else ""
    if view.missing and writer_note:
        notices, missing_note = tuple(line for line in notices if line != NO_GUIDE), writer_note
    return ui.div(
        *[ui.div(line, class_="spv-guide-note", role="note") for line in notices],
        ui.div(view.newer.note, class_="spv-guide-note", role="note") if view.newer else None,
        ui.div(missing_note, class_="spv-guide-note", role="note") if missing_note else None,
        _text_ui(view.text, mark) if view.text else None,
        ui.tags.details(
            ui.tags.summary("The places and steps, read from the recipe"),
            ui.tags.ul(*[_place_ui(place) for place in view.outline], class_="spv-guide-places"),
            open=True if not view.text else None,
            class_="spv-guide-outline") if view.outline else None,
        ui.div(view.outline_problem, class_="spv-guide-note") if view.outline_problem else None,
        _newer_ui(view.newer) if view.newer else None,
        class_="spv-guide-page")
