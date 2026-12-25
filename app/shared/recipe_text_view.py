"""The ONE element that shows the text of a recipe to read (items 638, 639): HOME's "?Recipe" page, BLUEPRINT's "Recipe text" tab and GALLERY's "YAML Example".

A recipe can come from somebody else: its text is put in the page as text (the tag escapes it), never run and never drawn as a page or as markdown. The box has a focus stop, so
that it can be scrolled with the keyboard. It only draws: which text is shown is the caller's.

# @deps
# provides: function:recipe_text_ui
# consumes: config/ui/theme.css (section 48)
# consumed_by: app/handlers/recipe_guide_handlers.py, app/blueprint/screen.py, app/handlers/gallery_handlers.py, app/tests/test_recipe_text_page.py
# doc: .claude/design/spaces/HOME.md (the recipe and its guide)
# @end_deps
"""
from __future__ import annotations

from shiny import ui


def recipe_text_ui(text: str, *, id: str | None = None, class_: str = ""):
    """`text` shown to be read; `id` and `class_` are the caller's own."""
    return ui.tags.pre(text, class_=f"spv-recipe-text {class_}".strip(), id=id, tabindex="0")
