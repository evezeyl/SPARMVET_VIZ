"""The ONE element that shows the text of a recipe to read (items 638, 639): HOME's "?Recipe" page, BLUEPRINT's "Recipe text" tab and GALLERY's "YAML Example".

A recipe can come from somebody else: every character of its text is escaped here, so it is never run and never drawn as a page or as markdown. The `#` comments are marked (another colour, italics;
item 667) where they stand, beside the part they belong to, and a long one is folded. The box has a focus stop, so that it can be scrolled with the keyboard. It only draws: which text is shown is the caller's.

# @deps
# provides: function:recipe_text_ui, constant:TEXT_CLASS, constant:MARKED_CLASS
# consumes: config/ui/theme.css (section 51), libs/utils/src/utils/recipe_flat_text.py (comment_spans, as_yaml_lines)
# consumed_by: app/handlers/recipe_guide_handlers.py, app/blueprint/screen.py, app/handlers/gallery_handlers.py, app/tests/test_recipe_text_page.py, app/tests/test_blueprint_tabs_below_map_browser.py, app/tests/test_blueprint_field_mark.py, app/tests/test_recipe_comments.py
# doc: .claude/design/spaces/HOME.md (the recipe and its guide)
# @end_deps
"""
from __future__ import annotations

from functools import lru_cache
from html import escape

from shiny import ui

from utils.recipe_flat_text import as_yaml_lines, comment_spans


TEXT_CLASS = "spv-recipe-text"          # the class of the element: who looks for the shown text on the page asks for this, not for a tag name
MARKED_CLASS = "spv-recipe-marked"
FOLD_LINES = 8          # PROVISIONAL: a block of more comment lines than this is folded
FOLD_CHARS = 600        # PROVISIONAL: so is a comment (block or single) longer than this


def _comment(text: str) -> str:
    return f'<span class="spv-recipe-comment">{escape(text)}</span>'


def _blocks(text: str) -> list:
    """(first, after last, lines) of each comment, comment lines that follow each other with nothing but blanks before them taken together."""
    blocks: list = []
    for first, last in comment_spans(text):
        own_line = not text[text.rfind("\n", 0, first) + 1:first].strip()
        if blocks and own_line and blocks[-1][3] and text[blocks[-1][1]:first].count("\n") == 1 and not text[blocks[-1][1]:first].strip():
            blocks[-1][1], blocks[-1][2] = last, blocks[-1][2] + 1
        else:
            blocks.append([first, last, 1, own_line])
    return [(first, last, lines) for first, last, lines, _ in blocks]


def _piece(text: str, blocks: list, start: int, stop: int, fold_ok) -> str:
    """`text[start:stop]` escaped, its comments marked; a long comment is folded unless `fold_ok` says no."""
    out, done = [], start
    for first, last, lines in blocks:
        first, last = max(first, start), min(last, stop)
        if first >= last:
            continue
        out.append(escape(text[done:first]))
        piece = text[first:last]
        if fold_ok(first, last) and (lines > FOLD_LINES or len(piece) > FOLD_CHARS):
            words = f"{lines} comment lines" if lines > 1 else "a long comment"
            out.append(f'<details class="spv-recipe-fold"><summary>{words}: {escape(piece.split(chr(10))[0][:80])} ...</summary>{_comment(piece)}</details>')
        else:
            out.append(_comment(piece))
        done = last
    out.append(escape(text[done:stop]))
    return "".join(out)


@lru_cache(maxsize=8)      # a long recipe takes about half a second to scan, and the page is drawn again at every change of mode
def _markup(text: str, marked: tuple | None = None) -> str:
    """The text escaped, with each comment marked and a long one in a closed fold. Only the tags written here are markup. Lines are shown as YAML reads them (`as_yaml_lines`).
    `marked` (first line, last line, from 1) stands in one box of its own; a comment that touches it is not folded, so that nothing marked is hidden."""
    text = as_yaml_lines(text)
    blocks = _blocks(text)
    if marked is None:
        return _piece(text, blocks, 0, len(text), lambda first, last: True)
    starts = [0] + [i + 1 for i, c in enumerate(text) if c == "\n"]
    first_line, last_line = marked
    begin = starts[min(max(first_line, 1), len(starts)) - 1]
    end = starts[last_line] if 0 < last_line < len(starts) else len(text)
    whole = {(a, b) for a, b, _ in blocks if b <= begin or a >= end}      # only a block wholly outside the mark may be folded

    def fold_ok(first: int, last: int) -> bool:
        return (first, last) in whole

    return (_piece(text, blocks, 0, begin, fold_ok) + f'<span class="{MARKED_CLASS}">' + _piece(text, blocks, begin, end, fold_ok) + "</span>"
            + _piece(text, blocks, end, len(text), fold_ok))


def recipe_text_ui(text: str, *, id: str | None = None, class_: str = "", marked: tuple | None = None):
    """`text` shown to be read, its comments told apart from the settings; `id` and `class_` are the caller's own. Every character of the text is escaped.
    `marked`: (first line, last line) to mark; the caller says in words which lines they are."""
    return ui.tags.div(ui.HTML(_markup(text, marked)), class_=f"{TEXT_CLASS} {class_}".strip(), id=id, tabindex="0")
